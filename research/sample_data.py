"""Rejection-sampling data generation (STaR, owner B).

Runs the harness prompts at temperature ~0.7, n samples per task, and keeps only
trajectories whose output passes the verifier sanity gate (+ soffice post-check)
and exactly matches the admitted train task's golden graded cells. Use
--split-file for benchmark work: it is the control that keeps held-out tasks and
held-out goldens out of sampling, filtering, and training.

  python research/sample_data.py --dataset-dir research/data/spreadsheetbench_verified_400 \
      --out-dir research/data/sft --n 8 [--ids ...] [--limit N] [--max-per-task 2]

Paths per task kind:
  cell-level  -> values-first generation, verified workbook read-back stored as JSON.
  sheet-level -> codegen prompt (openpyxl script, sandbox exec); on pass, graded
                 values are read back from the executed workbook. Regardless of
                 the verification path, records store the canonical values input
                 and an all-graded-cells JSON target for SFT; codegen prompts are
                 generation machinery, not the training input contract.

Outputs (out-dir):
  trajectories.jsonl  one record per verified sample (resume-aware)
  sft_train.jsonl     quick deduped/capped aggregate for sampling diagnostics
  sft_manifest.json   counts, token totals, model/temp, git sha

The trainable export is built separately with build_sft_clean.py, which verifies
graded-cell coverage, input contract, split provenance, and readiness.
"""

import argparse
import asyncio
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "research"))
sys.path.insert(0, str(ROOT / "harness"))
sys.path.insert(0, str(ROOT))

MAX_COMPLETION_LEN = 8000

import openpyxl  # noqa: E402
import build_sft_clean  # noqa: E402
import sb_split  # noqa: E402
from sb import answer_cells, load_dataset  # noqa: E402

from adapters import make_completer  # noqa: E402
from executor import run_snippet  # noqa: E402
from parsing import parse_answer, parse_code  # noqa: E402
from pipeline import _accept, _load_env, read_graded, write_output  # noqa: E402
from prompts import (  # noqa: E402
    CODEGEN_SYSTEM,
    SYSTEM_VALUES,
    build_codegen_prompt,
    build_values_prompt,
    classify,
)
from serializer import serialize_task_workbook  # noqa: E402


class SkipTask(Exception):
    """Raised when a task is deterministically unpassable (e.g. size gate)."""


# Tasks known to exceed MAX_COMPLETION_LEN even after diff compression.
KNOWN_TOO_LARGE = {"17-35", "23-24", "24-23"}


def _load_skip(out_dir: Path) -> set[str]:
    skip = set(KNOWN_TOO_LARGE)
    f = out_dir / "skip_ids.txt"
    if f.exists():
        skip |= {l.strip() for l in f.read_text().splitlines() if l.strip()}
    return skip


def _record_skip(out_dir: Path, task_id: str) -> None:
    with (out_dir / "skip_ids.txt").open("a") as f:
        f.write(task_id + "\n")


def _values_from_written(written: dict) -> str:
    """Convert a workbook read-back into the canonical all-graded-cells JSON."""
    def enc(v):
        if isinstance(v, (datetime.datetime, datetime.date)):
            return v.isoformat()
        if isinstance(v, datetime.time):
            return str(v)[:-3]
        return v

    cells = []
    for ref, v in written.items():
        sheet, _, coord = ref.rpartition("!")
        c = {"cell": coord, "value": enc(v)}
        if sheet:
            c["sheet"] = sheet
        cells.append(c)
    raw = json.dumps({"cells": cells}, ensure_ascii=False, separators=(",", ":"))
    canonical, error = build_sft_clean.canonical_completion(raw)
    if error == "too_long":
        raise AssertionError(f"completion too long: {len(raw)} chars")
    if error:
        raise ValueError(f"workbook read-back is not canonical values JSON: {error}")
    return canonical


def _golden_accept(task: dict, answer_json: str) -> bool:
    """Exact correctness gate; split filtering is the control that bars holdout goldens."""
    try:
        return not build_sft_clean.golden_mismatches(task, answer_json)
    except Exception:  # noqa: BLE001 — an unreadable golden/completion is not an accepted sample
        return False


def _already(path: Path) -> set[str]:
    done: set[str] = set()
    if not path.exists():
        return done
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        try:
            done.add(json.loads(line)["id"])
        except (json.JSONDecodeError, KeyError):
            continue
    return done


async def sample_task(complete, task: dict, args, sem: asyncio.Semaphore, tmp_dir: Path) -> list[dict]:
    """Return verified trajectory records for one task (up to max-per-task)."""
    kind = classify(task)
    wb0 = openpyxl.load_workbook(task["init_xlsx"])
    graded_refs = []
    for sheet, coord in answer_cells(task, wb0):
        ws = wb0[sheet] if sheet and sheet in wb0.sheetnames else wb0.active
        ref = f"{sheet or ws.title}!{coord}"
        graded_refs.append(ref)

    values_serialized = serialize_task_workbook(task, include_init_values=True)
    training_prompt = build_values_prompt(task, values_serialized)
    training_system = SYSTEM_VALUES

    if kind == "sheet-level":
        codegen_serialized = serialize_task_workbook(task, include_init_values=False)
        prompt = build_codegen_prompt(task, codegen_serialized, graded_refs)
        system = CODEGEN_SYSTEM
    else:
        prompt = training_prompt
        system = training_system

    kept: list[dict] = []
    seen: set[str] = set()
    tok = [0, 0]

    async def one_sample(idx: int) -> None:
        t0 = time.time()
        out_path = tmp_dir / f"{task['id']}.{idx}.xlsx"
        async with sem:
            try:
                text, in_tok, out_tok = await complete(prompt, system)
            except Exception as e:  # noqa: BLE001
                print(f"  {task['id']} sample {idx}: {type(e).__name__}: {e}"[:160], flush=True)
                return
        tok[0] += in_tok or 0
        tok[1] += out_tok or 0
        try:
            if kind == "sheet-level":
                code = parse_code(text)
                result = await asyncio.to_thread(run_snippet, code, task["init_xlsx"], str(out_path))
                if not result["ok"]:
                    return
                info = await asyncio.to_thread(read_graded, task, out_path)
                ok, _ = _accept(task, out_path, info["graded"], info["written"])
                if not ok:
                    return
                answer_json = _values_from_written(info["written"])
                assert len(answer_json) <= MAX_COMPLETION_LEN, f"completion too long: {len(answer_json)} chars"
                if not _golden_accept(task, answer_json):
                    return
                key = answer_json
            else:
                answer = parse_answer(text)
                info = await asyncio.to_thread(write_output, task, answer, out_path)
                ok, _ = _accept(task, out_path, info["graded"], info["written"])
                if not ok:
                    return
                answer_json = _values_from_written(info["written"])
                assert len(answer_json) <= MAX_COMPLETION_LEN, f"completion too long: {len(answer_json)} chars"
                if not _golden_accept(task, answer_json):
                    return
                key = answer_json
        except SkipTask:
            raise
        except AssertionError as e:
            # Size gate is deterministic: if one sample is too large, all will be.
            print(f"  {task['id']}: size gate -> skipping task ({e})"[:160], flush=True)
            raise SkipTask(str(e)) from e
        except Exception as e:  # noqa: BLE001
            print(f"  {task['id']} sample {idx}: {type(e).__name__}: {e}"[:160], flush=True)
            return
        finally:
            out_path.unlink(missing_ok=True)
        if key in seen:
            return
        seen.add(key)
        kept.append({
            "id": task["id"],
            "kind": kind,
            "path": "codegen-readback" if kind == "sheet-level" else "values",
            "system": training_system,
            "prompt": training_prompt,
            "completion": answer_json,
            "sample_idx": idx,
            "latency_s": round(time.time() - t0, 1),
            "in_tokens": in_tok,
            "out_tokens": out_tok,
        })

    # Run samples concurrently, but stop as soon as the size gate fires — it is
    # deterministic for a task, so all remaining samples would also exceed 8k.
    pending = {asyncio.create_task(one_sample(i)) for i in range(args.n)}
    too_long_streak = 0
    while pending:
        done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
        for fut in done:
            try:
                await fut
            except asyncio.CancelledError:
                pass
            except SkipTask:
                too_long_streak += 1
                if too_long_streak >= 2:
                    for t in pending:
                        t.cancel()
                    pending.clear()
                    break
            except Exception:
                pass
    if too_long_streak:
        _record_skip(tmp_dir.parent, task["id"])
    print(f"{task['id']:<8} {kind:<11} kept {len(kept)}/{args.n}  tok {tok[0]}/{tok[1]}", flush=True)
    return kept[: args.max_per_task]


def build_sft(traj_path: Path, out_dir: Path, max_per_task: int, split=None, split_file: str | None = None) -> dict:
    allowed_ids = split_train_ids(split) if split is not None else None
    records, seen = [], set()
    for line in traj_path.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if allowed_ids is not None and str(r["id"]) not in allowed_ids:
            raise SystemExit(f"refusing trajectory outside frozen train split: {r['id']}")
        key = (r["id"], r["completion"])
        if key in seen:
            continue
        seen.add(key)
        records.append(r)
    per_task: dict[str, list] = {}
    for r in records:
        per_task.setdefault(r["id"], []).append(r)
    balanced = []
    for tid in sorted(per_task):
        balanced.extend(per_task[tid][:max_per_task])
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "sft_train.jsonl").open("w") as f:
        for r in balanced:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    cell = [r for r in balanced if r["kind"] == "cell-level"]
    sheet = [r for r in balanced if r["kind"] == "sheet-level"]
    manifest = {
        "built_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "git_sha": subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT
        ).stdout.strip(),
        "model": os.environ.get("SAMPLING_MODEL", "Qwen/Qwen3.8-27B"),
        "temperature": float(os.environ.get("TINKER_TEMPERATURE", "0.7")),
        "n_per_task": os.environ.get("SAMPLING_N", ""),
        "total_verified": len(records),
        "kept": len(balanced),
        "cell_level": len(cell),
        "sheet_level": len(sheet),
        "tasks_with_trajectory": len(per_task),
        "in_tokens": sum(r.get("in_tokens") or 0 for r in records),
        "out_tokens": sum(r.get("out_tokens") or 0 for r in records),
    }
    if split is not None:
        manifest["split"] = {
            "path": str(split_file) if split_file else "",
            "split_hash": split["split_hash"],
            "part": "train",
            "train_count": split["train_count"],
            "holdout_count": split["holdout_count"],
        }
    (out_dir / "sft_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def split_train_ids(split: dict) -> set[str]:
    return {str(tid) for tid in split["train_ids"]}


async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--dataset-dir", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--ids", help="comma-separated task ids (default: all)")
    p.add_argument("--split-file", help="frozen split JSON; restricts sampling to train ids")
    p.add_argument("--limit", type=int, default=0, help="first N tasks only (pilot)")
    p.add_argument("--n", type=int, default=8)
    p.add_argument("--concurrency", type=int, default=6)
    p.add_argument("--max-per-task", type=int, default=2)
    p.add_argument("--model", default="tinker:Qwen/Qwen3.8-27B")
    p.add_argument("--no-build", action="store_true", help="skip SFT build at end")
    args = p.parse_args()

    _load_env()
    os.environ.setdefault("TINKER_TEMPERATURE", "0.7")
    os.environ["SAMPLING_N"] = str(args.n)
    os.environ["SAMPLING_MODEL"] = args.model.split(":", 1)[1].split("|")[0]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_dir / "tmp_outputs"
    tmp_dir.mkdir(exist_ok=True)

    tasks = load_dataset(args.dataset_dir)
    requested = {i.strip() for i in args.ids.split(",") if i.strip()} if args.ids else None
    split = None
    if args.split_file:
        split = sb_split.load_verified_split(args.split_file, args.dataset_dir)
        try:
            tasks = sb_split.filter_train_tasks(tasks, split, requested)
        except ValueError as exc:
            raise SystemExit(str(exc))
    elif requested:
        tasks = [t for t in tasks if t["id"] in requested]
    if args.limit:
        tasks = tasks[: args.limit]
    done = _already(out_dir / "trajectories.jsonl")
    skip = _load_skip(out_dir)
    before = len(tasks)
    tasks = [t for t in tasks if t["id"] not in done and t["id"] not in skip]
    import random

    random.Random(42).shuffle(tasks)  # fixed seed: interleave cell/sheet kinds
    print(f"sampling {len(tasks)}/{before} tasks  n={args.n}  temp={os.environ['TINKER_TEMPERATURE']}  skip {before - len(tasks)}", flush=True)

    complete = make_completer(args.model, temperature=0.7)
    sem = asyncio.Semaphore(args.concurrency)
    traj_path = out_dir / "trajectories.jsonl"
    totals = [0, 0, 0]

    for task in tasks:
        kept = await sample_task(complete, task, args, sem, tmp_dir)
        with traj_path.open("a") as f:
            for r in kept:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        totals[0] += len(kept)
        totals[1] += sum(r.get("in_tokens") or 0 for r in kept)
        totals[2] += sum(r.get("out_tokens") or 0 for r in kept)
        print(f"progress: {totals[0]} trajectories, in {totals[1]}, out {totals[2]}", flush=True)

    if not args.no_build:
        m = build_sft(traj_path, out_dir, args.max_per_task, split=split, split_file=args.split_file)
        print("manifest: " + json.dumps(m), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
