"""Build a split-safe, parse-clean SFT set for SpreadsheetBench.

Every record must belong to the frozen train split, parse under the canonical
output schema, normalize to sorted minified JSON, cover exactly the graded cells,
and match the train task's golden workbook under the scorer's value equality.
Held-out records are excluded and counted. Training inputs are re-rendered under
the canonical values contract even when verification used codegen, so a codegen
prompt is never paired with a values answer. With explicit --from-train-goldens,
the same export is built zero-spend directly from train-split golden workbooks;
held-out goldens remain forbidden. The manifest records split, serializer,
input/output contract, readiness, provenance, and output hashes so the trainer
can reject stale, degenerate, or tainted data.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
HARNESS = REPO / "harness"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(HARNESS) not in sys.path:
    sys.path.insert(0, str(HARNESS))

import openpyxl
from openpyxl.utils.cell import coordinate_to_tuple

import sb_split
from sb import answer_cells, load_answer_values, load_dataset, values_equal
from prompts import SYSTEM_VALUES, build_values_prompt
from serializer import serialize_task_workbook

DEFAULT_TRAJECTORIES = ROOT / "data" / "sft" / "trajectories.jsonl"
DEFAULT_OUT_DIR = ROOT / "data" / "sft" / "clean_300_100_v1"
SERIALIZER_PATH = REPO / "harness" / "serializer.py"
INPUT_CONTRACT = "values-all-graded-cells-v1"
OUTPUT_CONTRACT = (
    '{"cells":[{"cell":"A1","value":<str|int|float|bool|null>,'
    '"sheet":"OptionalSheet"}]}'
)
MAX_COMPLETION_CHARS = 8000
DEFAULT_MIN_KIND_COVERAGE = 0.20
CELL_RE = re.compile(r"^[A-Z]{1,3}[1-9][0-9]*$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}([T ][0-9:.]+)?$")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def expected_kind(instruction_type: str) -> str:
    return "sheet-level" if "sheet" in (instruction_type or "").lower() else "cell-level"


def _cell_sort_key(item: dict):
    row, col = coordinate_to_tuple(item["cell"])
    return (item.get("sheet") or "", row, col)


def _object_without_duplicate_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate object key: {key}")
        out[key] = value
    return out


def canonical_completion(raw, max_chars: int = MAX_COMPLETION_CHARS):
    """Return (canonical_text, None) or (None, rejection_reason)."""
    if not isinstance(raw, str):
        return None, "not_string"
    try:
        data = json.loads(raw, object_pairs_hook=_object_without_duplicate_keys)
    except ValueError:
        return None, "parse_error"
    if not isinstance(data, dict) or set(data) != {"cells"}:
        return None, "schema_error"
    cells = data["cells"]
    if not isinstance(cells, list) or not cells:
        return None, "empty_cells"
    seen = set()
    bare_coords = set()
    explicit_coords = set()
    normalized = []
    for item in cells:
        if not isinstance(item, dict):
            return None, "schema_error"
        if not {"cell", "value"} <= set(item) or not set(item) <= {"cell", "value", "sheet"}:
            return None, "schema_error"
        cell = item["cell"]
        if not isinstance(cell, str) or not CELL_RE.match(cell):
            return None, "schema_error"
        sheet = item.get("sheet")
        if sheet is not None and (not isinstance(sheet, str) or not sheet):
            return None, "schema_error"
        value = item["value"]
        if isinstance(value, float) and not math.isfinite(value):
            return None, "schema_error"
        if not (value is None or isinstance(value, (str, int, float, bool))):
            return None, "schema_error"
        key = (sheet or "", cell)
        if key in seen:
            return None, "duplicate_cell"
        if sheet is None:
            if cell in explicit_coords:
                return None, "duplicate_cell"
            bare_coords.add(cell)
        else:
            if cell in bare_coords:
                return None, "duplicate_cell"
            explicit_coords.add(cell)
        seen.add(key)
        entry = {"cell": cell, "value": value}
        if sheet is not None:
            entry["sheet"] = sheet
        normalized.append(entry)
    normalized.sort(key=_cell_sort_key)
    canonical = json.dumps({"cells": normalized}, ensure_ascii=False, separators=(",", ":"))
    if len(canonical) > max_chars:
        return None, "too_long"
    return canonical, None


def canonical_training_input(task: dict) -> tuple[str, str]:
    """Render the input contract used for values-output SFT."""
    workbook_text = serialize_task_workbook(task, include_init_values=True)
    return SYSTEM_VALUES, build_values_prompt(task, workbook_text)


def resolve_completion_cells(task: dict, canonical: str) -> tuple[list[tuple[str, str]], dict[tuple[str, str], object]]:
    """Resolve a canonical completion against the task's graded-cell namespace."""
    wb = openpyxl.load_workbook(task["init_xlsx"])
    pairs = list(answer_cells(task, wb))
    expected_rows = []
    for sheet, coord in pairs:
        expected_rows.append((sheet or wb.active.title, coord))
    coord_counts = Counter(coord for _sheet, coord in expected_rows)

    actual: dict[tuple[str, str], object] = {}
    for item in json.loads(canonical)["cells"]:
        sheet = item.get("sheet")
        coord = item["cell"]
        if sheet:
            key = (sheet, coord)
        elif coord_counts[coord] == 1:
            target_sheet = next(title for title, expected_coord in expected_rows if expected_coord == coord)
            key = (target_sheet, coord)
        else:
            key = ("", coord)
        actual[key] = item["value"]
    return expected_rows, actual


def graded_cell_coverage(task: dict, canonical: str) -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
    """Return (missing, extra) graded-cell keys for a canonical completion.

    Bare cells count only when the coordinate is unique across the graded range,
    matching the runtime writer's ambiguity rule.
    """
    expected_rows, actual = resolve_completion_cells(task, canonical)
    expected = set(expected_rows)
    actual_keys = set(actual)
    return expected - actual_keys, actual_keys - expected


def _json_compare_value(value):
    """Convert ISO date/datetime JSON strings before using the scorer's equality."""
    if isinstance(value, str) and ISO_DATE_RE.match(value.strip()):
        try:
            return datetime.datetime.fromisoformat(value.strip().replace(" ", "T"))
        except ValueError:
            return value
    return value


def golden_mismatches(task: dict, canonical: str, actual=None) -> list[tuple[str, str]]:
    """Return graded-cell keys whose values differ from the train task's golden workbook."""
    if actual is None:
        _expected_rows, actual = resolve_completion_cells(task, canonical)
    golden = load_answer_values(task["golden_xlsx"], task)
    mismatches = []
    for key, gold_value in golden.items():
        if key not in actual or not values_equal(gold_value, _json_compare_value(actual[key])):
            mismatches.append(key)
    return mismatches


def assess_readiness(
    selected: list[dict],
    split: dict,
    task_types: dict[str, str],
    min_kind_coverage: float,
) -> dict:
    """Measure unique train-task coverage per instruction kind.

    This is an anti-degenerate-data gate, not a statistical power target. The
    trainer refuses the dataset by default when either kind is absent or when
    either kind covers too little of its frozen train stratum.
    """
    if not (0.0 <= min_kind_coverage <= 1.0):
        raise ValueError("min_kind_coverage must be between 0 and 1")
    train_ids = {str(tid) for tid in split["train_ids"]}
    kinds = ("cell-level", "sheet-level")
    train_tasks_by_kind = {
        kind: {tid for tid in train_ids if expected_kind(task_types.get(tid, "")) == kind}
        for kind in kinds
    }
    selected_ids = {str(r["id"]) for r in selected}
    selected_tasks_by_kind = {
        kind: selected_ids & train_tasks_by_kind[kind]
        for kind in kinds
    }
    coverage = {}
    reasons = []
    for kind in kinds:
        total = len(train_tasks_by_kind[kind])
        count = len(selected_tasks_by_kind[kind])
        fraction = (count / total) if total else 0.0
        coverage[kind] = {
            "selected_tasks": count,
            "train_tasks": total,
            "fraction": round(fraction, 6),
        }
        if count == 0:
            reasons.append(f"no {kind} train tasks selected")
        elif fraction < min_kind_coverage:
            reasons.append(
                f"{kind} coverage {fraction:.1%} is below required {min_kind_coverage:.1%} "
                f"({count}/{total} train tasks)"
            )
    return {
        "ready": not reasons,
        "reasons": reasons,
        "min_kind_coverage": min_kind_coverage,
        "coverage": coverage,
    }


def task_diverse_records(per_task: dict[str, list[dict]], max_per_task: int) -> list[dict]:
    """Cap repetitions per task while putting first accepts for all tasks first."""
    rounds: list[list[dict]] = [[] for _ in range(max_per_task)]
    for tid in sorted(per_task):
        chosen = sorted(per_task[tid], key=lambda r: r["completion"])[:max_per_task]
        for idx, record in enumerate(chosen):
            rounds[idx].append(record)
    return [record for round_records in rounds for record in round_records]


def balance(sheet: list[dict], cell: list[dict], target_sheet: float) -> list[dict]:
    if not (0.0 < target_sheet < 1.0):
        raise ValueError("target_sheet must be between 0 and 1")
    if not sheet or not cell:
        chosen = sheet + cell
    else:
        n_sheet, n_cell = len(sheet), len(cell)
        needed_cell = int(round(n_sheet * (1 - target_sheet) / target_sheet))
        if needed_cell <= n_cell:
            chosen = sheet + cell[:needed_cell]
        else:
            keep_sheet = min(n_sheet, int(round(n_cell * target_sheet / (1 - target_sheet))))
            chosen = sheet[:keep_sheet] + cell
    return sorted(chosen, key=lambda r: (r["kind"], r["id"], r["completion"]))


def _encode_golden_value(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.isoformat()
    if isinstance(value, datetime.time):
        return str(value)[:-3]
    raise TypeError(f"unsupported golden scalar type: {type(value).__name__}")


def golden_completion(task: dict, max_chars: int = MAX_COMPLETION_CHARS):
    """Extract a canonical values completion from a train task's golden workbook."""
    try:
        values = load_answer_values(task["golden_xlsx"], task)
    except Exception:  # noqa: BLE001 — extraction reports unreadable inputs uniformly
        return None, "golden_render_error"
    cells = []
    try:
        for (sheet, coord), value in values.items():
            item = {"cell": coord, "value": _encode_golden_value(value)}
            if sheet:
                item["sheet"] = sheet
            cells.append(item)
        raw = json.dumps({"cells": cells}, ensure_ascii=False, separators=(",", ":"))
    except (TypeError, ValueError):
        return None, "unsupported_golden_scalar"
    return canonical_completion(raw, max_chars)


def materialize_train_golden_records(
    tasks_by_id: dict[str, dict],
    train_ids: set[str],
    task_types: dict[str, str],
    max_chars: int = MAX_COMPLETION_CHARS,
) -> tuple[list[dict], dict[str, int]]:
    """Create zero-spend candidate records from train goldens for explicit SFT supervision."""
    records = []
    skipped: Counter = Counter()
    for tid in sorted(train_ids):
        task = tasks_by_id.get(tid)
        if task is None:
            skipped["unknown_task_id"] += 1
            continue
        completion, error = golden_completion(task, max_chars)
        if error:
            skipped[error] += 1
            continue
        records.append({
            "id": tid,
            "kind": expected_kind(task_types[tid]),
            "path": "train-golden",
            "system": "train golden extraction",
            "prompt": "train golden extraction",
            "completion": completion,
            "sample_idx": 0,
            "latency_s": 0.0,
            "in_tokens": 0,
            "out_tokens": 0,
            "provenance": "train_golden_workbook",
        })
    return records, dict(sorted(skipped.items()))


def build(
    trajectories=None,
    out_dir=DEFAULT_OUT_DIR,
    split_path=sb_split.DEFAULT_SPLIT,
    dataset_dir=sb_split.DEFAULT_DATASET,
    max_per_task: int = 2,
    target_sheet: float = 0.60,
    max_chars: int = MAX_COMPLETION_CHARS,
    min_kind_coverage: float = DEFAULT_MIN_KIND_COVERAGE,
    serializer_path=SERIALIZER_PATH,
    from_train_goldens: bool = False,
    no_balance: bool = False,
):
    if trajectories is None and not from_train_goldens:
        trajectories = DEFAULT_TRAJECTORIES
    trajectories = Path(trajectories) if trajectories is not None else None
    out_dir = Path(out_dir)
    split = sb_split.load_verified_split(split_path, dataset_dir)
    task_types = sb_split.load_task_types(dataset_dir)
    tasks_by_id = {str(task["id"]): task for task in load_dataset(dataset_dir)}
    train_ids = {str(tid) for tid in split["train_ids"]}
    holdout_ids = {str(tid) for tid in split["holdout_ids"]}
    training_inputs: dict[str, tuple[str, str]] = {}

    rejected: Counter = Counter()
    raw_records: list[dict] = []
    golden_extraction = None
    if from_train_goldens:
        raw_records, golden_extraction = materialize_train_golden_records(
            tasks_by_id,
            train_ids,
            task_types,
            max_chars,
        )
    else:
        for line in trajectories.read_text().splitlines():
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError:
                rejected["invalid_json_line"] += 1
                continue
            if not isinstance(record, dict):
                rejected["invalid_record"] += 1
                continue
            raw_records.append(record)

    records: list[dict] = []
    for record in raw_records:
        tid = str(record.get("id", ""))
        if tid in holdout_ids:
            rejected["holdout_id"] += 1
            continue
        if tid not in train_ids:
            rejected["not_in_train_split"] += 1
            continue
        if tid not in task_types:
            rejected["unknown_task_id"] += 1
            continue
        if record.get("kind") != expected_kind(task_types[tid]):
            rejected["kind_mismatch"] += 1
            continue
        canonical, error = canonical_completion(record.get("completion"), max_chars)
        if error:
            rejected[error] += 1
            continue
        try:
            expected_rows, actual_values = resolve_completion_cells(tasks_by_id[tid], canonical)
        except Exception:  # noqa: BLE001 — count and exclude the broken task input
            rejected["coverage_render_error"] += 1
            continue
        expected_keys = set(expected_rows)
        actual_keys = set(actual_values)
        missing = expected_keys - actual_keys
        extra = actual_keys - expected_keys
        if missing:
            rejected["missing_graded_cells"] += 1
            continue
        if extra:
            rejected["extra_output_cells"] += 1
            continue
        try:
            mismatches = golden_mismatches(tasks_by_id[tid], canonical, actual_values)
        except Exception:  # noqa: BLE001 — count and exclude the broken task input
            rejected["golden_render_error"] += 1
            continue
        if mismatches:
            rejected["golden_mismatch"] += 1
            continue
        if not isinstance(record.get("prompt"), str) or not record["prompt"].strip():
            rejected["empty_prompt"] += 1
            continue
        if not isinstance(record.get("system"), str) or not record["system"].strip():
            rejected["empty_system"] += 1
            continue
        if tid not in training_inputs:
            try:
                training_inputs[tid] = canonical_training_input(tasks_by_id[tid])
            except Exception:  # noqa: BLE001 — count and exclude the broken task input
                rejected["input_render_error"] += 1
                continue
        system, prompt = training_inputs[tid]
        records.append(
            dict(
                record,
                system=system,
                prompt=prompt,
                completion=canonical,
                input_contract=INPUT_CONTRACT,
            )
        )

    per_task: dict[str, list[dict]] = {}
    seen = set()
    for record in records:
        key = (record["id"], record["completion"])
        if key in seen:
            rejected["duplicate"] += 1
            continue
        seen.add(key)
        per_task.setdefault(record["id"], []).append(record)

    sheet: list[dict] = []
    cell: list[dict] = []
    for record in task_diverse_records(per_task, max_per_task):
        (sheet if record["kind"] == "sheet-level" else cell).append(record)
    if no_balance:
        selected = sorted(sheet + cell, key=lambda r: (r["kind"], r["id"], r["completion"]))
    else:
        selected = balance(sheet, cell, target_sheet)
    readiness = assess_readiness(selected, split, task_types, min_kind_coverage)

    if any(str(r["id"]) in holdout_ids for r in selected):
        raise SystemExit("internal error: held-out record selected for SFT")
    if not selected:
        source = "train golden workbooks" if from_train_goldens else f"trajectories in {trajectories}"
        raise SystemExit(f"no valid train-split records found in {source}")

    out_dir.mkdir(parents=True, exist_ok=True)
    sft_path = out_dir / "sft_train.jsonl"
    fireworks_path = out_dir / "fireworks_sft.jsonl"
    manifest_path = out_dir / "manifest.json"
    with sft_path.open("w", encoding="utf-8") as sft_f, fireworks_path.open("w", encoding="utf-8") as fw_f:
        for record in selected:
            sft_f.write(json.dumps(record, ensure_ascii=False) + "\n")
            row = {
                "messages": [
                    {"role": "system", "content": record["system"]},
                    {"role": "user", "content": record["prompt"]},
                    {"role": "assistant", "content": record["completion"]},
                ]
            }
            fw_f.write(json.dumps(row, ensure_ascii=False) + "\n")

    git_sha = ""
    try:
        git_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=REPO
        ).stdout.strip()
    except OSError:
        pass

    if from_train_goldens:
        input_meta = {
            "source": "train_golden_workbooks",
            "golden_extraction": golden_extraction or {},
        }
    else:
        input_meta = {
            "source": "trajectory_file",
            "trajectories_path": str(trajectories),
            "trajectories_sha256": sha256_file(trajectories),
        }

    source_protocol = (
        "direct train-golden canonical targets"
        if from_train_goldens
        else "candidate train outputs filtered by train goldens"
    )
    manifest = {
        "built_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_sha": git_sha,
        "protocol": (
            f"train split only; {source_protocol}; canonical parse-clean completions "
            "exactly matching train golden graded cells; no held-out ids in SFT or RL feedback"
        ),
        "split": {
            "path": str(split_path),
            "split_hash": split["split_hash"],
            "file_sha256": sha256_file(split_path),
            "part": "train",
            "train_count": split["train_count"],
            "holdout_count": split["holdout_count"],
        },
        "dataset": {
            "dataset_json_sha256": split["source"]["dataset_json_sha256"],
        },
        "contract": {
            "input_contract": INPUT_CONTRACT,
            "system_sha256": _sha256_text(SYSTEM_VALUES),
            "serializer_file": "harness/serializer.py",
            "serializer_sha256": sha256_file(serializer_path),
            "output_contract": OUTPUT_CONTRACT,
            "output_contract_sha256": _sha256_text(OUTPUT_CONTRACT),
            "max_completion_chars": max_chars,
        },
        "inputs": input_meta,
        "parameters": {
            "max_per_task": max_per_task,
            "target_sheet_ratio": None if no_balance else target_sheet,
            "balance_classes": not no_balance,
            "min_kind_coverage": min_kind_coverage,
        },
        "readiness": readiness,
        "kept": len(selected),
        "cell_level": sum(1 for r in selected if r["kind"] == "cell-level"),
        "sheet_level": sum(1 for r in selected if r["kind"] == "sheet-level"),
        "kept_task_count": len({r["id"] for r in selected}),
        "kept_task_ids": sorted({str(r["id"]) for r in selected}),
        "holdout_records_included": 0,
        "rejected": dict(sorted(rejected.items())),
        "tokens": {
            "in_tokens": sum(int(r.get("in_tokens") or 0) for r in selected),
            "out_tokens": sum(int(r.get("out_tokens") or 0) for r in selected),
        },
        "outputs": {
            "sft_train_jsonl": {
                "path": sft_path.name,
                "sha256": sha256_file(sft_path),
                "records": len(selected),
            },
            "fireworks_jsonl": {
                "path": fireworks_path.name,
                "sha256": sha256_file(fireworks_path),
                "records": len(selected),
            },
        },
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trajectories", default=None)
    parser.add_argument(
        "--from-train-goldens",
        action="store_true",
        help="zero-spend SFT supervision extracted directly from train-split golden workbooks",
    )
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--split", default=str(sb_split.DEFAULT_SPLIT))
    parser.add_argument("--dataset-dir", default=str(sb_split.DEFAULT_DATASET))
    parser.add_argument("--max-per-task", type=int, default=2)
    parser.add_argument("--target-sheet", type=float, default=0.60)
    parser.add_argument(
        "--no-balance",
        action="store_true",
        help="keep all valid train records instead of downsampling to target-sheet",
    )
    parser.add_argument("--max-chars", type=int, default=MAX_COMPLETION_CHARS)
    parser.add_argument("--min-kind-coverage", type=float, default=DEFAULT_MIN_KIND_COVERAGE)
    args = parser.parse_args(argv)

    manifest = build(
        trajectories=args.trajectories,
        out_dir=args.out_dir,
        split_path=args.split,
        dataset_dir=args.dataset_dir,
        max_per_task=args.max_per_task,
        target_sheet=args.target_sheet,
        max_chars=args.max_chars,
        min_kind_coverage=args.min_kind_coverage,
        from_train_goldens=args.from_train_goldens,
        no_balance=args.no_balance,
    )
    print(
        json.dumps(
            {
                "out_dir": str(Path(args.out_dir)),
                "kept": manifest["kept"],
                "cell_level": manifest["cell_level"],
                "sheet_level": manifest["sheet_level"],
                "kept_task_count": manifest["kept_task_count"],
                "holdout_records_included": manifest["holdout_records_included"],
                "rejected": manifest["rejected"],
                "inputs": manifest["inputs"],
                "readiness": manifest["readiness"],
                "split_hash": manifest["split"]["split_hash"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
