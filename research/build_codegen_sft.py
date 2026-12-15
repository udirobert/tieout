"""Build a split-safe Fireworks SFT export from accepted codegen trajectories.

Every row must belong to the frozen train split, carry the exact canonical
codegen input, normalize to the canonical fenced-script output, execute safely,
and reproduce the train task's golden graded cells. The builder re-renders
inputs and re-executes scripts locally, so stale prompt/serializer versions or
accidentally corrupted trajectories do not reach training.
"""

from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
for path in (str(ROOT),):
    if path not in sys.path:
        sys.path.insert(0, path)

import codegen_sft
import sb_split
from build_sft_clean import expected_kind, task_diverse_records
from sb import load_dataset

DEFAULT_TRAJECTORIES = ROOT / "data" / "sft" / "codegen_values_excluded_v1" / "codegen_trajectories.jsonl"
DEFAULT_OUT_DIR = ROOT / "data" / "sft" / "codegen_clean_values_excluded_v1"
SERIALIZER_PATH = REPO / "harness" / "serializer.py"
DEFAULT_MIN_TARGET_COVERAGE = 0.30


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def validate_trajectory_record(
    record: dict,
    *,
    task: dict,
    expected_system: str,
    expected_prompt: str,
    max_script_chars: int,
    verify_dir,
) -> tuple[dict | None, str | None]:
    if record.get("input_contract") != codegen_sft.CODEGEN_INPUT_CONTRACT:
        return None, "input_contract_mismatch"
    if record.get("output_contract") != codegen_sft.CODEGEN_OUTPUT_CONTRACT:
        return None, "output_contract_mismatch"
    if record.get("system") != expected_system or record.get("prompt") != expected_prompt:
        return None, "stale_input"
    canonical, code, error = codegen_sft.canonical_script_completion(
        record.get("completion"), max_chars=max_script_chars
    )
    if error:
        return None, error
    if canonical != record.get("completion"):
        return None, "not_canonical"
    meta, verify_error = codegen_sft.execute_and_verify_script(task, code, verify_dir)
    if verify_error:
        return None, "reverify_" + verify_error
    clean = dict(record)
    clean["completion"] = canonical
    clean["script_sha256"] = codegen_sft.sha256_text(code)
    if meta:
        clean.update(meta)
    return clean, None


def build(
    trajectories=DEFAULT_TRAJECTORIES,
    out_dir=DEFAULT_OUT_DIR,
    split_path=sb_split.DEFAULT_SPLIT,
    dataset_dir=sb_split.DEFAULT_DATASET,
    *,
    target_group: str = "values-excluded",
    max_per_task: int = 2,
    max_script_chars: int = codegen_sft.DEFAULT_MAX_SCRIPT_CHARS,
    min_target_coverage: float = DEFAULT_MIN_TARGET_COVERAGE,
) -> dict:
    trajectories = Path(trajectories)
    out_dir = Path(out_dir)
    if max_per_task <= 0:
        raise ValueError("max_per_task must be positive")
    if not (0.0 <= min_target_coverage <= 1.0):
        raise ValueError("min_target_coverage must be between 0 and 1")

    split = sb_split.load_verified_split(split_path, dataset_dir)
    task_types = sb_split.load_task_types(dataset_dir)
    tasks_by_id = {str(task["id"]): task for task in load_dataset(dataset_dir)}
    train_ids = {str(tid) for tid in split["train_ids"]}
    holdout_ids = {str(tid) for tid in split["holdout_ids"]}
    eligible_tasks, selection = codegen_sft.select_codegen_tasks(
        split_path,
        dataset_dir,
        target_group=target_group,
    )
    eligible_ids = {task["id"] for task in eligible_tasks}

    rejected: Counter = Counter()
    valid: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="codegen-sft-verify-") as verify_tmp:
        for line_no, line in enumerate(trajectories.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError:
                rejected["invalid_json_line"] += 1
                continue
            tid = str(record.get("id", ""))
            if tid in holdout_ids:
                raise SystemExit(f"line {line_no}: held-out trajectory id {tid} is forbidden")
            if tid not in train_ids:
                rejected["not_in_train_split"] += 1
                continue
            if tid not in eligible_ids:
                rejected["outside_target_group"] += 1
                continue
            if record.get("target_group") != target_group:
                rejected["target_group_mismatch"] += 1
                continue
            if record.get("kind") != expected_kind(task_types.get(tid, "")):
                rejected["kind_mismatch"] += 1
                continue
            try:
                expected_system, expected_prompt = codegen_sft.canonical_codegen_input(tasks_by_id[tid])
            except Exception:  # noqa: BLE001 — broken input rendering rejects the row
                rejected["input_render_error"] += 1
                continue
            clean, error = validate_trajectory_record(
                record,
                task=tasks_by_id[tid],
                expected_system=expected_system,
                expected_prompt=expected_prompt,
                max_script_chars=max_script_chars,
                verify_dir=Path(verify_tmp) / f"row-{line_no}",
            )
            if error:
                rejected[error] += 1
                continue
            valid.append(clean)

    deduped = []
    seen = set()
    for record in sorted(valid, key=lambda r: (r["id"], int(r.get("sample_idx") or 0), r["completion"])):
        key = (record["id"], record["script_sha256"])
        if key in seen:
            rejected["duplicate_script"] += 1
            continue
        seen.add(key)
        deduped.append(record)

    per_task: dict[str, list[dict]] = {}
    for record in deduped:
        per_task.setdefault(record["id"], []).append(record)
    selected = task_diverse_records(per_task, max_per_task)
    if not selected:
        raise SystemExit("no valid train codegen records remained after verification")

    covered_ids = {record["id"] for record in selected}
    eligible_count = len(eligible_ids)
    coverage_fraction = len(covered_ids) / eligible_count if eligible_count else 0.0
    eligible_kind_counts = Counter(expected_kind(task_types.get(tid, "")) for tid in eligible_ids)
    covered_kind_counts = Counter(expected_kind(task_types.get(tid, "")) for tid in covered_ids)
    kind_coverage = {
        kind: {
            "covered": covered_kind_counts.get(kind, 0),
            "eligible": count,
            "fraction": round(covered_kind_counts.get(kind, 0) / count, 6) if count else 0.0,
        }
        for kind, count in sorted(eligible_kind_counts.items())
    }
    reasons = []
    if coverage_fraction < min_target_coverage:
        reasons.append(
            f"target coverage {coverage_fraction:.1%} is below required "
            f"{min_target_coverage:.1%} ({len(covered_ids)}/{eligible_count} tasks)"
        )
    for kind, coverage in kind_coverage.items():
        if coverage["fraction"] < min_target_coverage:
            reasons.append(
                f"{kind} target coverage {coverage['fraction']:.1%} is below required "
                f"{min_target_coverage:.1%} ({coverage['covered']}/{coverage['eligible']} tasks)"
            )
    readiness = {
        "ready": not reasons,
        "reasons": reasons,
        "target_group": target_group,
        "min_target_coverage": min_target_coverage,
        "covered_tasks": len(covered_ids),
        "eligible_tasks": eligible_count,
        "fraction": round(coverage_fraction, 6),
        "kind_coverage": kind_coverage,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    sft_path = out_dir / "sft_train.jsonl"
    fireworks_path = out_dir / "fireworks_sft.jsonl"
    write_jsonl(sft_path, selected)
    fireworks_rows = [
        {
            "messages": [
                {"role": "system", "content": record["system"]},
                {"role": "user", "content": record["prompt"]},
                {"role": "assistant", "content": record["completion"]},
            ]
        }
        for record in selected
    ]
    write_jsonl(fireworks_path, fireworks_rows)

    manifest = {
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "git_sha": subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=REPO
        ).stdout.strip(),
        "split": {
            "name": split["name"],
            "split_hash": split["split_hash"],
            "part": "train",
            "train_count": split["train_count"],
            "holdout_count": split["holdout_count"],
            "file_sha256": codegen_sft.sha256_file(split_path),
        },
        "dataset": {
            "dataset_dir": str(dataset_dir),
            "dataset_json_sha256": split["source"]["dataset_json_sha256"],
        },
        "contract": {
            "input_contract": codegen_sft.CODEGEN_INPUT_CONTRACT,
            "input_contract_sha256": codegen_sft.sha256_text(codegen_sft.CODEGEN_INPUT_CONTRACT),
            "output_contract": codegen_sft.CODEGEN_OUTPUT_CONTRACT,
            "output_contract_sha256": codegen_sft.sha256_text(codegen_sft.CODEGEN_OUTPUT_CONTRACT),
            "serializer_file": "harness/serializer.py",
            "serializer_sha256": codegen_sft.sha256_file(SERIALIZER_PATH),
            "codegen_sft_file": "research/codegen_sft.py",
            "codegen_sft_sha256": codegen_sft.sha256_file(ROOT / "codegen_sft.py"),
            "max_script_chars": max_script_chars,
        },
        "inputs": {
            "source": "verified_codegen_rejection_sampling",
            "trajectories": str(trajectories),
            "trajectories_sha256": codegen_sft.sha256_file(trajectories),
        },
        "target_selection": {
            "target_group": target_group,
            "eligible_count": selection["eligible_count"],
            "eligible_ids": selection["selected_ids"],
            "kind_counts": selection["kind_counts"],
        },
        "parameters": {
            "max_per_task": max_per_task,
            "min_target_coverage": min_target_coverage,
        },
        "readiness": readiness,
        "kept": len(selected),
        "cell_level": sum(1 for r in selected if r["kind"] == "cell-level"),
        "sheet_level": sum(1 for r in selected if r["kind"] == "sheet-level"),
        "kept_task_count": len(covered_ids),
        "kept_task_ids": sorted(covered_ids),
        "holdout_records_included": 0,
        "rejected": dict(sorted(rejected.items())),
        "tokens": {
            "in_tokens": sum(int(r.get("in_tokens") or 0) for r in selected),
            "out_tokens": sum(int(r.get("out_tokens") or 0) for r in selected),
        },
        "accepted_sample_cost_usd": sum(float(r.get("cost_usd") or 0) for r in selected),
        "script_chars": {
            "max": max(int(r.get("script_chars") or 0) for r in selected),
            "mean": round(sum(int(r.get("script_chars") or 0) for r in selected) / len(selected), 1),
        },
        "outputs": {
            "sft_train_jsonl": {
                "path": sft_path.name,
                "sha256": codegen_sft.sha256_file(sft_path),
                "records": len(selected),
            },
            "fireworks_jsonl": {
                "path": fireworks_path.name,
                "sha256": codegen_sft.sha256_file(fireworks_path),
                "records": len(selected),
            },
        },
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trajectories", default=str(DEFAULT_TRAJECTORIES))
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--split", default=str(sb_split.DEFAULT_SPLIT))
    parser.add_argument("--dataset-dir", default=str(sb_split.DEFAULT_DATASET))
    parser.add_argument("--target-group", default="values-excluded")
    parser.add_argument("--max-per-task", type=int, default=2)
    parser.add_argument("--max-script-chars", type=int, default=codegen_sft.DEFAULT_MAX_SCRIPT_CHARS)
    parser.add_argument("--min-target-coverage", type=float, default=DEFAULT_MIN_TARGET_COVERAGE)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        manifest = build(
            trajectories=args.trajectories,
            out_dir=args.out_dir,
            split_path=args.split,
            dataset_dir=args.dataset_dir,
            target_group=args.target_group,
            max_per_task=args.max_per_task,
            max_script_chars=args.max_script_chars,
            min_target_coverage=args.min_target_coverage,
        )
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    print(json.dumps({
        "kept": manifest["kept"],
        "kept_task_count": manifest["kept_task_count"],
        "cell_level": manifest["cell_level"],
        "sheet_level": manifest["sheet_level"],
        "readiness": manifest["readiness"],
        "rejected": manifest["rejected"],
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
