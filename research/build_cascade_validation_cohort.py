"""Build a zero-spend train-validation cohort for the values/codegen cascade.

The cohort is the part of the train-only `values-excluded` codegen target
population that was absent from both SFT exports: absent from the direct-values
export because its canonical values answer was not representable/within budget,
and absent from the codegen export because rejection sampling never produced an
accepted script for that task. "Absent" means absent from these SFT exports; it
is not a claim about what the base model saw during pretraining.

The builder performs no inference and uses no holdout tasks. It independently
recomputes the frozen target selection, validates the two training manifests
against the frozen split, and writes a local gitignored cohort manifest only
when `--write` is passed.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
HARNESS = REPO / "harness"
for path in (str(ROOT), str(HARNESS)):
    if path not in sys.path:
        sys.path.insert(0, path)

import sb_split
from build_sft_clean import expected_kind
from codegen_sft import graded_cell_count, select_codegen_tasks
from sb import load_dataset

DEFAULT_VALUES_MANIFEST = ROOT / "data" / "sft" / "golden_300_100_v1" / "manifest.json"
DEFAULT_CODEGEN_MANIFEST = (
    ROOT / "data" / "sft" / "codegen_values_excluded_combined_v1" / "built" / "manifest.json"
)
DEFAULT_OUT_DIR = ROOT / "data" / "validation" / "cascade_values_excluded_train_v1"
SCHEMA = "cascade-values-excluded-train-validation-v1"


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_json(path, label: str) -> dict:
    path = Path(path)
    try:
        data = json.loads(path.read_text())
    except FileNotFoundError as exc:
        raise ValueError(f"{label} manifest not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} manifest is not valid JSON: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{label} manifest must be a JSON object: {path}")
    return data


def kept_task_ids(manifest: dict, label: str) -> list[str]:
    ids = manifest.get("kept_task_ids")
    if not isinstance(ids, list) or not all(isinstance(tid, str) for tid in ids):
        raise ValueError(f"{label} manifest must contain a string kept_task_ids list")
    if len(ids) != len(set(ids)):
        raise ValueError(f"{label} manifest contains duplicate kept_task_ids")
    return ids


def validate_export_files(
    manifest: dict,
    manifest_path,
    label: str,
    kept_ids: list[str],
) -> dict:
    """Validate the manifest's export hashes and row/task identity mapping.

    The Fireworks export does not retain task IDs, so the cohort builder cannot
    prove task membership from that file alone. It therefore validates both export
    hashes and uses the paired `sft_train.jsonl` rows as the identity-bearing
    export. The trainer's own dry-run validation is still the authority on the
    row-by-row prompt/completion transformation.
    """
    manifest_path = Path(manifest_path)
    outputs = manifest.get("outputs") or {}
    result = {}
    for key in ("sft_train_jsonl", "fireworks_jsonl"):
        info = outputs.get(key) or {}
        relative = info.get("path")
        expected_sha = info.get("sha256")
        expected_records = info.get("records")
        if not relative or not expected_sha or not isinstance(expected_records, int):
            raise ValueError(f"{label} manifest outputs.{key} is incomplete")
        path = manifest_path.parent / relative
        if not path.exists():
            raise ValueError(f"{label} export file missing: {path}")
        actual_sha = sb_split.sha256_file(path)
        if actual_sha != expected_sha:
            raise ValueError(f"{label} export hash mismatch for {path}")
        with path.open(encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
        if len(rows) != expected_records:
            raise ValueError(f"{label} export row-count mismatch for {path}")
        result[key] = {"rows": rows, "path": path, "sha256": actual_sha}

    sft_rows = result["sft_train_jsonl"]["rows"]
    row_ids = []
    for index, row in enumerate(sft_rows, start=1):
        tid = row.get("id")
        if not isinstance(tid, str):
            raise ValueError(f"{label} sft_train row {index} lacks a string id")
        row_ids.append(tid)
    if set(row_ids) != set(kept_ids):
        raise ValueError(
            f"{label} sft_train row task IDs do not match kept_task_ids; "
            "refusing to infer cascade validation provenance"
        )
    result["row_count"] = len(sft_rows)
    result["unique_task_count"] = len(set(row_ids))
    return result


def validate_manifest_common(
    manifest: dict,
    label: str,
    *,
    split_hash: str,
    dataset_sha256: str,
) -> None:
    split = manifest.get("split") or {}
    if split.get("split_hash") != split_hash:
        raise ValueError(
            f"{label} manifest split hash {split.get('split_hash')!r} does not match "
            f"the frozen split {split_hash!r}"
        )
    if split.get("part") != "train":
        raise ValueError(f"{label} manifest is not marked as a train-part export")
    if manifest.get("holdout_records_included") != 0:
        raise ValueError(f"{label} manifest does not record zero holdout rows")
    dataset = manifest.get("dataset") or {}
    if dataset.get("dataset_json_sha256") not in (None, dataset_sha256):
        raise ValueError(f"{label} manifest dataset.json sha256 mismatch")


def build_cohort(
    *,
    split_path=sb_split.DEFAULT_SPLIT,
    dataset_dir=sb_split.DEFAULT_DATASET,
    values_manifest_path=DEFAULT_VALUES_MANIFEST,
    codegen_manifest_path=DEFAULT_CODEGEN_MANIFEST,
) -> dict:
    split = sb_split.load_verified_split(split_path, dataset_dir)
    dataset_sha256 = sb_split.sha256_file(Path(dataset_dir) / "dataset.json")
    values_manifest = load_json(values_manifest_path, "values-SFT")
    codegen_manifest = load_json(codegen_manifest_path, "codegen-SFT")
    validate_manifest_common(
        values_manifest,
        "values-SFT",
        split_hash=split["split_hash"],
        dataset_sha256=dataset_sha256,
    )
    validate_manifest_common(
        codegen_manifest,
        "codegen-SFT",
        split_hash=split["split_hash"],
        dataset_sha256=dataset_sha256,
    )

    _tasks, target_selection = select_codegen_tasks(
        split_path,
        dataset_dir,
        target_group="values-excluded",
    )
    target_ids = [str(tid) for tid in target_selection["selected_ids"]]
    manifest_target = (codegen_manifest.get("target_selection") or {}).get("eligible_ids")
    if manifest_target != target_ids:
        raise ValueError(
            "codegen-SFT manifest target_selection.eligible_ids does not match "
            "the independently recomputed values-excluded target population"
        )

    train_ids = {str(tid) for tid in split["train_ids"]}
    holdout_ids = {str(tid) for tid in split["holdout_ids"]}
    values_ids = kept_task_ids(values_manifest, "values-SFT")
    codegen_ids = kept_task_ids(codegen_manifest, "codegen-SFT")
    values_exports = validate_export_files(
        values_manifest,
        values_manifest_path,
        "values-SFT",
        values_ids,
    )
    codegen_exports = validate_export_files(
        codegen_manifest,
        codegen_manifest_path,
        "codegen-SFT",
        codegen_ids,
    )
    values_set = set(values_ids)
    codegen_set = set(codegen_ids)
    target_set = set(target_ids)

    if not values_set <= train_ids:
        raise ValueError("values-SFT kept_task_ids include ids outside the frozen train split")
    if values_set & holdout_ids:
        raise ValueError("values-SFT kept_task_ids include holdout ids")
    if not codegen_set <= target_set:
        outside = sorted(codegen_set - target_set)
        raise ValueError(
            "codegen-SFT kept_task_ids include ids outside the values-excluded target: "
            + ",".join(outside[:8])
        )
    if codegen_set & holdout_ids:
        raise ValueError("codegen-SFT kept_task_ids include holdout ids")

    exclusions = target_selection.get("values_exclusions") or {}
    values_missing = sorted(train_ids - values_set)
    if sorted(exclusions) != values_missing:
        raise ValueError(
            "values-SFT training complement does not match the independently recomputed "
            "canonical-values exclusion set; refusing to infer cascade validation provenance"
        )

    validation_ids = [tid for tid in target_ids if tid not in codegen_set]
    validation_set = set(validation_ids)
    overlap_values = sorted(validation_set & values_set)
    overlap_codegen = sorted(validation_set & codegen_set)
    overlap_holdout = sorted(validation_set & holdout_ids)
    if overlap_values or overlap_codegen or overlap_holdout:
        raise ValueError(
            "validation cohort contamination: "
            f"values={overlap_values}, codegen={overlap_codegen}, holdout={overlap_holdout}"
        )

    tasks_by_id = {str(task["id"]): task for task in load_dataset(dataset_dir)}
    rows = []
    for tid in validation_ids:
        task = tasks_by_id[tid]
        kind = expected_kind(task.get("instruction_type", ""))
        rows.append(
            {
                "id": tid,
                "instruction_type": task.get("instruction_type", ""),
                "kind": kind,
                "values_exclusion_reason": exclusions.get(tid),
                "graded_cells": graded_cell_count(task),
            }
        )

    values_path = Path(values_manifest_path)
    codegen_path = Path(codegen_manifest_path)
    values_manifest_sha256 = sb_split.sha256_file(values_path)
    codegen_manifest_sha256 = sb_split.sha256_file(codegen_path)
    kind_counts = dict(Counter(row["kind"] for row in rows))
    stable = {
        "schema": SCHEMA,
        "split": {
            "path": str(split_path),
            "file_sha256": sb_split.sha256_file(split_path),
            "split_hash": split["split_hash"],
            "train_count": split["train_count"],
            "holdout_count": split["holdout_count"],
        },
        "inputs": {
            "values_sft_manifest": {
                "path": str(values_path),
                "sha256": values_manifest_sha256,
                "kept_task_count": len(values_ids),
                "sft_train_row_count": values_exports["row_count"],
                "sft_train_unique_task_count": values_exports["unique_task_count"],
            },
            "codegen_sft_manifest": {
                "path": str(codegen_path),
                "sha256": codegen_manifest_sha256,
                "kept_task_count": len(codegen_ids),
                "kept_row_count": codegen_manifest.get("kept"),
                "sft_train_row_count": codegen_exports["row_count"],
                "sft_train_unique_task_count": codegen_exports["unique_task_count"],
            },
        },
        "selection": {
            "target_group": "values-excluded",
            "target_task_count": len(target_ids),
            "target_ids": target_ids,
            "codegen_sft_task_count": len(codegen_ids),
            "codegen_sft_task_ids": codegen_ids,
            "validation_task_count": len(validation_ids),
            "validation_ids": validation_ids,
            "kind_counts": kind_counts,
            "graded_cells_total": sum(row["graded_cells"] for row in rows),
        },
        "contamination_checks": {
            "target_selection_matches_codegen_manifest": True,
            "values_training_complement_matches_canonical_exclusions": True,
            "values_export_rows_match_manifest": True,
            "codegen_export_rows_match_manifest": True,
            "validation_intersect_values_sft_ids": overlap_values,
            "validation_intersect_codegen_sft_ids": overlap_codegen,
            "validation_intersect_holdout_ids": overlap_holdout,
        },
        "tasks": rows,
        "limitations": [
            "Cohort membership means absence from these two SFT exports, not a guarantee about base-model pretraining exposure.",
            "This cohort covers only the values-excluded large-output-interface population; it does not provide uncontaminated compact-task validation because the values-SFT export included most compact train tasks.",
            "Because codegen-SFT coverage arose from rejection-sampling acceptance, this cohort is enriched for tasks the teacher failed to solve; it is a hard, nonrandom validation slice rather than a representative sample of the 36-task target population.",
            "The cohort is intentionally train-only and does not include holdout IDs, holdout contents, or holdout verifier feedback.",
        ],
    }
    cohort = dict(stable)
    identity = {
        "schema": SCHEMA,
        "split_hash": split["split_hash"],
        "values_sft_manifest_sha256": values_manifest_sha256,
        "codegen_sft_manifest_sha256": codegen_manifest_sha256,
        "target_ids": target_ids,
        "codegen_sft_task_ids": codegen_ids,
        "validation_ids": validation_ids,
        "tasks": rows,
    }
    cohort["cohort_sha256"] = sha256_text(canonical_json(identity))
    cohort["created_at"] = (
        datetime.datetime.now(datetime.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )
    return cohort


def write_cohort(cohort: dict, out_dir=DEFAULT_OUT_DIR, *, overwrite: bool = False) -> Path:
    out_dir = Path(out_dir)
    path = out_dir / "cohort.json"
    rendered = json.dumps(cohort, indent=2, sort_keys=True) + "\n"
    if path.exists():
        if path.read_text() == rendered:
            return path
        if not overwrite:
            raise ValueError(f"refusing to overwrite differing cohort artifact: {path}")
    out_dir.mkdir(parents=True, exist_ok=True)
    path.write_text(rendered)
    return path


def print_summary(cohort: dict) -> None:
    selection = cohort["selection"]
    print("Cascade train-validation cohort (zero spend; no network calls):")
    print(f"  split hash: {cohort['split']['split_hash']}")
    print(
        f"  validation tasks: {selection['validation_task_count']} "
        f"of {selection['target_task_count']} values-excluded target tasks "
        f"({selection['kind_counts']})"
    )
    print(f"  codegen-SFT tasks excluded from validation: {selection['codegen_sft_task_count']}")
    print(f"  graded cells: {selection['graded_cells_total']}")
    print(f"  cohort hash: {cohort['cohort_sha256']}")
    print("  validation ids: " + ",".join(selection["validation_ids"]))


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", default=str(sb_split.DEFAULT_DATASET))
    parser.add_argument("--split", default=str(sb_split.DEFAULT_SPLIT))
    parser.add_argument("--values-manifest", default=str(DEFAULT_VALUES_MANIFEST))
    parser.add_argument("--codegen-manifest", default=str(DEFAULT_CODEGEN_MANIFEST))
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--write", action="store_true", help="write cohort.json under --out-dir")
    parser.add_argument("--overwrite", action="store_true", help="replace a differing existing cohort artifact")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        cohort = build_cohort(
            split_path=args.split,
            dataset_dir=args.dataset_dir,
            values_manifest_path=args.values_manifest,
            codegen_manifest_path=args.codegen_manifest,
        )
        print_summary(cohort)
        if args.write:
            path = write_cohort(cohort, args.out_dir, overwrite=args.overwrite)
            print(f"  wrote: {path}")
        else:
            print("  pass --write to persist the local gitignored artifact")
        return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
