"""Combine zero-spend cascade validation artifacts without new inference.

The inputs are the train-validation cohort manifest plus already generated and
already scored values/codegen arm artifacts. This script does not call a model
and does not read golden workbooks directly. It validates task-ID provenance,
reconstructs the inference-time fallback trigger from values response contract
fields, and combines the deterministic scored outputs into cascade metrics.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SCHEMA = "cascade-validation-analysis-v1"
TRIGGER = "missing_output_or_missing_required_cells"
DEFAULT_COHORT = ROOT / "data" / "validation" / "cascade_values_excluded_train_v1" / "cohort.json"
DEFAULT_VALUES_DIR = ROOT / "data" / "eval" / "fireworks_values_cascade_validation_v1"
DEFAULT_CODEGEN_DIR = ROOT / "data" / "eval" / "fireworks_codegen_cascade_validation_v1"
DEFAULT_OUT = ROOT / "data" / "validation" / "cascade_values_excluded_train_v1" / "cascade_analysis.json"


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_jsonl(path) -> list[dict]:
    path = Path(path)
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_json(path, label: str) -> dict:
    path = Path(path)
    try:
        data = json.loads(path.read_text())
    except FileNotFoundError as exc:
        raise ValueError(f"{label} not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} is not valid JSON: {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{label} must contain a JSON object: {path}")
    return data


def cohort_identity(cohort: dict) -> dict:
    inputs = cohort.get("inputs") or {}
    selection = cohort.get("selection") or {}
    return {
        "schema": cohort.get("schema"),
        "split_hash": (cohort.get("split") or {}).get("split_hash"),
        "values_sft_manifest_sha256": (inputs.get("values_sft_manifest") or {}).get("sha256"),
        "codegen_sft_manifest_sha256": (inputs.get("codegen_sft_manifest") or {}).get("sha256"),
        "target_ids": selection.get("target_ids"),
        "codegen_sft_task_ids": selection.get("codegen_sft_task_ids"),
        "validation_ids": selection.get("validation_ids"),
        "tasks": cohort.get("tasks"),
    }


def validated_cohort(path) -> dict:
    cohort = load_json(path, "cohort artifact")
    if cohort.get("schema") != "cascade-values-excluded-train-validation-v1":
        raise ValueError(f"unsupported cohort schema: {cohort.get('schema')!r}")
    expected = sha256_text(canonical_json(cohort_identity(cohort)))
    if cohort.get("cohort_sha256") != expected:
        raise ValueError("cohort artifact hash does not match its selection contents")
    validation_ids = (cohort.get("selection") or {}).get("validation_ids")
    tasks = cohort.get("tasks")
    if not isinstance(validation_ids, list) or not validation_ids:
        raise ValueError("cohort artifact has no validation_ids")
    if len(validation_ids) != len(set(validation_ids)):
        raise ValueError("cohort validation_ids contain duplicates")
    if not isinstance(tasks, list) or {row.get("id") for row in tasks} != set(validation_ids):
        raise ValueError("cohort tasks do not exactly match validation_ids")
    return cohort


def index_unique(rows: list[dict], label: str) -> dict[str, dict]:
    out = {}
    for row in rows:
        tid = str(row.get("id") or "")
        if not tid:
            raise ValueError(f"{label} contains a row without an id")
        if tid in out:
            raise ValueError(f"{label} contains duplicate id {tid}")
        out[tid] = row
    return out


def load_arm(
    arm_dir, arm: str, label: str
) -> tuple[dict[str, dict], dict[str, dict], str | None]:
    arm_path = Path(arm_dir) / arm
    responses = index_unique(read_jsonl(arm_path / "responses.jsonl"), f"{label} responses")
    scored = load_json(arm_path / "scored_items.json", f"{label} scored items")
    items = index_unique(scored.get("items") or [], f"{label} scored items")
    models = set()
    for tid, row in responses.items():
        if row.get("arm") != arm:
            raise ValueError(
                f"{label} response {tid} has arm {row.get('arm')!r}, expected {arm!r}"
            )
        model = row.get("model")
        if not isinstance(model, str) or not model:
            raise ValueError(f"{label} response {tid} lacks a model id")
        models.add(model)
    if len(models) > 1:
        raise ValueError(f"{label} responses mix multiple models: {sorted(models)}")
    return responses, items, next(iter(models)) if models else None


def should_fallback(values_response: dict) -> bool:
    return not bool(values_response.get("output")) or bool(
        values_response.get("coverage_missing_cells")
    )


def outcome(item: dict, graded_cells: int, label: str) -> tuple[int, bool]:
    if item.get("status") == "graded":
        if item.get("cells") != graded_cells:
            raise ValueError(
                f"{label} graded-cell count {item.get('cells')} does not match cohort metadata {graded_cells}"
            )
        return int(item.get("correct") or 0), bool(item.get("pass"))
    return 0, False


def rounded(value: float | None, digits: int = 4) -> float | None:
    return round(value, digits) if value is not None else None


def summarize_selection(rows: list[dict]) -> dict:
    correct = sum(row["correct"] for row in rows)
    cells = sum(row["graded_cells"] for row in rows)
    passes = sum(row["pass"] for row in rows)
    return {
        "tasks": len(rows),
        "passes": passes,
        "pass_rate": rounded(passes / len(rows)) if rows else None,
        "correct_cells": correct,
        "graded_cells": cells,
        "cell_accuracy": rounded(correct / cells) if cells else None,
    }


def kind_breakdown(rows: list[dict]) -> dict:
    return {
        kind: summarize_selection([row for row in rows if row["kind"] == kind])
        for kind in sorted({row["kind"] for row in rows})
    }


def numeric_sum(rows: list[dict], key: str) -> float | None:
    values = [row.get(key) for row in rows]
    if not all(isinstance(value, (int, float)) for value in values):
        return None
    return float(sum(values))


def numeric_sum_empty_zero(rows: list[dict], key: str) -> float | None:
    if not rows:
        return 0.0
    return numeric_sum(rows, key)


def codegen_execution_sum_ms(rows: list[dict]) -> float:
    """Sum actual script runtime, treating never-executed scripts as zero.

    Contract-rejected responses never enter the executor and therefore have no
    duration. A missing duration on any other execution status is malformed and
    fails closed.
    """
    total = 0.0
    for row in rows:
        value = row.get("execution_duration_ms")
        if isinstance(value, (int, float)):
            total += float(value)
            continue
        status = row.get("execution_status")
        if status != "rejected_contract":
            raise ValueError(
                f"codegen response {row.get('id')} has execution status {status!r} "
                "but no execution_duration_ms"
            )
    return total


def analyze(
    *,
    cohort_path=DEFAULT_COHORT,
    values_dir=DEFAULT_VALUES_DIR,
    codegen_dir=DEFAULT_CODEGEN_DIR,
    values_arm: str = "tuned",
    codegen_arm: str = "tuned",
) -> dict:
    cohort_path = Path(cohort_path)
    cohort = validated_cohort(cohort_path)
    selection = cohort["selection"]
    validation_ids = [str(tid) for tid in selection["validation_ids"]]
    validation_set = set(validation_ids)
    cohort_rows = {str(row["id"]): row for row in cohort["tasks"]}

    values_responses, values_items, values_model = load_arm(
        values_dir, values_arm, "values arm"
    )

    if set(values_responses) != validation_set:
        missing = sorted(validation_set - set(values_responses))
        extra = sorted(set(values_responses) - validation_set)
        raise ValueError(
            "values arm responses do not exactly match the cohort; "
            f"missing={missing[:8]}, extra={extra[:8]}"
        )
    if set(values_items) != validation_set:
        raise ValueError("values arm scored items do not exactly match the cohort")

    triggered_ids = [tid for tid in validation_ids if should_fallback(values_responses[tid])]
    triggered_set = set(triggered_ids)
    if triggered_set:
        codegen_responses, codegen_items, codegen_model = load_arm(
            codegen_dir, codegen_arm, "codegen arm"
        )
    else:
        codegen_responses, codegen_items, codegen_model = {}, {}, None
    if set(codegen_responses) != triggered_set:
        missing = sorted(triggered_set - set(codegen_responses))
        extra = sorted(set(codegen_responses) - triggered_set)
        raise ValueError(
            "codegen arm responses do not exactly match the inference-time trigger set; "
            f"missing={missing[:8]}, extra={extra[:8]}"
        )
    if set(codegen_items) != triggered_set:
        raise ValueError("codegen arm scored items do not exactly match the trigger set")

    rows = []
    values_rows = []
    cascade_rows = []
    for tid in validation_ids:
        cohort_row = cohort_rows[tid]
        graded_cells = int(cohort_row["graded_cells"])
        kind = cohort_row["kind"]
        values_correct, values_pass = outcome(values_items[tid], graded_cells, f"values item {tid}")
        triggered = tid in triggered_set
        codegen_correct = None
        codegen_pass = None
        codegen_status = None
        if triggered:
            codegen_correct, codegen_pass = outcome(
                codegen_items[tid], graded_cells, f"codegen item {tid}"
            )
            codegen_status = codegen_items[tid].get("status")
        chosen_correct = codegen_correct if triggered else values_correct
        chosen_pass = codegen_pass if triggered else values_pass
        base = {
            "id": tid,
            "kind": kind,
            "graded_cells": graded_cells,
            "correct": values_correct,
            "pass": values_pass,
        }
        values_rows.append(base)
        cascade_rows.append({**base, "correct": chosen_correct, "pass": chosen_pass})
        rows.append(
            {
                "id": tid,
                "kind": kind,
                "graded_cells": graded_cells,
                "triggered": triggered,
                "chosen_stage": "codegen" if triggered else "values",
                "chosen_arm": codegen_arm if triggered else values_arm,
                "values_status": values_items[tid].get("status"),
                "values_correct": values_correct,
                "values_pass": values_pass,
                "values_output": bool(values_responses[tid].get("output")),
                "values_coverage_missing_cells": values_responses[tid].get("coverage_missing_cells"),
                "codegen_status": codegen_status,
                "codegen_correct": codegen_correct,
                "codegen_pass": codegen_pass,
                "cascade_correct": chosen_correct,
                "cascade_pass": chosen_pass,
            }
        )

    values_response_rows = [values_responses[tid] for tid in validation_ids]
    codegen_response_rows = [codegen_responses[tid] for tid in triggered_ids]
    values_cost = numeric_sum(values_response_rows, "cost_usd")
    codegen_cost = numeric_sum_empty_zero(codegen_response_rows, "cost_usd")
    total_cost = (
        values_cost + codegen_cost
        if values_cost is not None and codegen_cost is not None
        else None
    )
    values_api_ms = numeric_sum(values_response_rows, "latency_ms")
    codegen_api_ms = numeric_sum_empty_zero(codegen_response_rows, "latency_ms")
    codegen_execution_ms = codegen_execution_sum_ms(codegen_response_rows)
    serial_api_ms = (
        values_api_ms + codegen_api_ms
        if values_api_ms is not None and codegen_api_ms is not None
        else None
    )
    values_summary = summarize_selection(values_rows)
    cascade_summary = summarize_selection(cascade_rows)
    added_passes = cascade_summary["passes"] - values_summary["passes"]

    missing_output_ids = [
        tid for tid in validation_ids if not bool(values_responses[tid].get("output"))
    ]
    missing_output_set = set(missing_output_ids)
    missing_output_rows = []
    for row in rows:
        use_codegen = row["id"] in missing_output_set
        missing_output_rows.append(
            {
                "graded_cells": row["graded_cells"],
                "correct": row["codegen_correct"] if use_codegen else row["values_correct"],
                "pass": row["codegen_pass"] if use_codegen else row["values_pass"],
            }
        )
    missing_output_codegen_rows = [
        codegen_responses[tid] for tid in missing_output_ids
    ]
    missing_output_codegen_cost = numeric_sum_empty_zero(
        missing_output_codegen_rows, "cost_usd"
    )
    missing_output_total_cost = (
        values_cost + missing_output_codegen_cost
        if values_cost is not None and missing_output_codegen_cost is not None
        else None
    )
    missing_output_summary = summarize_selection(missing_output_rows)

    result = {
        "schema": SCHEMA,
        "trigger": TRIGGER,
        "cohort": {
            "path": str(cohort_path),
            "sha256": sha256_file(cohort_path),
            "cohort_sha256": cohort["cohort_sha256"],
            "split_hash": cohort["split"]["split_hash"],
            "validation_task_count": len(validation_ids),
            "validation_ids": validation_ids,
        },
        "inputs": {
            "values_dir": str(values_dir),
            "codegen_dir": str(codegen_dir),
            "values_arm": values_arm,
            "codegen_arm": codegen_arm,
            "values_model": values_model,
            "codegen_model": codegen_model,
        },
        "trigger_summary": {
            "triggered_count": len(triggered_ids),
            "triggered_rate": rounded(len(triggered_ids) / len(validation_ids)),
            "triggered_ids": triggered_ids,
            "not_triggered_ids": [tid for tid in validation_ids if tid not in triggered_set],
        },
        "values_only": values_summary,
        "codegen_on_triggered": summarize_selection(
            [
                {
                    "graded_cells": row["graded_cells"],
                    "correct": row["codegen_correct"] or 0,
                    "pass": bool(row["codegen_pass"]),
                }
                for row in rows
                if row["triggered"]
            ]
        ),
        "cascade": cascade_summary,
        "missing_output_only_counterfactual": {
            **missing_output_summary,
            "triggered_count": len(missing_output_ids),
            "triggered_ids": missing_output_ids,
            "codegen_cost_usd": missing_output_codegen_cost,
            "total_cost_usd": missing_output_total_cost,
            "note": (
                "Counterfactual recombination of the same generated outputs using "
                "codegen only when values produced no workbook; not a separate run."
            ),
        },
        "kind_breakdown": {
            "values_only": kind_breakdown(values_rows),
            "cascade": kind_breakdown(cascade_rows),
        },
        "deltas": {
            "passes_cascade_minus_values": added_passes,
            "pass_rate_cascade_minus_values": rounded(
                cascade_summary["pass_rate"] - values_summary["pass_rate"]
            ),
            "cell_accuracy_cascade_minus_values": rounded(
                cascade_summary["cell_accuracy"] - values_summary["cell_accuracy"]
            ),
            "marginal_cost_per_added_pass_usd": (
                rounded(codegen_cost / added_passes, 8)
                if added_passes > 0 and codegen_cost is not None
                else None
            ),
        },
        "cost_and_latency": {
            "values_cost_usd": values_cost,
            "codegen_cost_usd": codegen_cost,
            "total_cost_usd": total_cost,
            "mean_values_api_latency_s": (
                rounded(values_api_ms / len(validation_ids) / 1000, 3)
                if values_api_ms is not None
                else None
            ),
            "mean_serial_api_latency_s": (
                rounded(serial_api_ms / len(validation_ids) / 1000, 3)
                if serial_api_ms is not None
                else None
            ),
            "mean_codegen_execution_latency_per_cohort_task_s": (
                rounded(codegen_execution_ms / len(validation_ids) / 1000, 3)
                if codegen_execution_ms is not None
                else None
            ),
            "latency_note": (
                "API latency excludes local values workbook writing; codegen execution "
                "duration is reported separately."
            ),
        },
        "tasks": rows,
        "caveats": [
            (
                "This analysis combines already generated and already scored deterministic "
                "outputs; it performs no inference."
            ),
            (
                "The fallback trigger uses only inference-time contract evidence: missing "
                "output or omitted required graded cells."
            ),
            "Incomplete arm artifacts fail closed rather than being scored as model failures.",
            (
                "The cohort is enriched for tasks the codegen teacher failed to solve and "
                "is not a representative sample of the target population."
            ),
            (
                "The cohort does not validate compact-task trigger rates because values-SFT "
                "included most compact train tasks."
            ),
        ],
    }
    return result


def write_analysis(result: dict, out_path=DEFAULT_OUT) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return out_path


def print_summary(result: dict) -> None:
    print("Cascade validation analysis (zero spend; no network calls):")
    print(f"  trigger: {result['trigger_summary']['triggered_count']}/{result['cohort']['validation_task_count']}")
    print(
        "  values-only: "
        f"{result['values_only']['passes']}/{result['values_only']['tasks']} pass, "
        f"cell_accuracy={result['values_only']['cell_accuracy']}"
    )
    print(
        "  cascade: "
        f"{result['cascade']['passes']}/{result['cascade']['tasks']} pass, "
        f"cell_accuracy={result['cascade']['cell_accuracy']}"
    )
    print(f"  cost: {result['cost_and_latency']['total_cost_usd']}")


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", default=str(DEFAULT_COHORT))
    parser.add_argument("--values-dir", default=str(DEFAULT_VALUES_DIR))
    parser.add_argument("--codegen-dir", default=str(DEFAULT_CODEGEN_DIR))
    parser.add_argument("--values-arm", default="tuned")
    parser.add_argument("--codegen-arm", default="tuned")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        result = analyze(
            cohort_path=args.cohort,
            values_dir=args.values_dir,
            codegen_dir=args.codegen_dir,
            values_arm=args.values_arm,
            codegen_arm=args.codegen_arm,
        )
        path = write_analysis(result, args.out)
        print_summary(result)
        print(f"  wrote: {path}")
        return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
