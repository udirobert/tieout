"""Compare codegen decoding strategies without new inference.

Inputs are already generated and already scored train-validation artifacts for
max-reasoning codegen, high-reasoning cap-failure probes, and high-reasoning
control probes. The script validates exact coverage, reconstructs deterministic
decode-fallback invocation costs, and recombines scorer outputs. It performs no
model calls and no golden-workbook reads.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import analyze_cascade_validation as acv
from analyze_codegen_decode_fallback import cap_failure_ids

SCHEMA = "codegen-decode-strategy-analysis-v1"
DEFAULT_COHORT = acv.DEFAULT_COHORT
DEFAULT_VALUES_DIR = acv.DEFAULT_VALUES_DIR
DEFAULT_MAX_CODEGEN_DIR = acv.DEFAULT_CODEGEN_DIR
DEFAULT_HIGH_CAP_DIR = ROOT / "data" / "eval" / "fireworks_codegen_reasoning_high_cap_v1"
DEFAULT_HIGH_CONTROLS_DIR = ROOT / "data" / "eval" / "fireworks_codegen_reasoning_high_controls_v1"
DEFAULT_OUT = (
    ROOT
    / "data"
    / "validation"
    / "cascade_values_excluded_train_v1"
    / "decode_strategy_analysis.json"
)

STRATEGIES = ("max_only", "high_first", "max_then_high", "high_then_max")


def usage_totals(rows: list[dict]) -> dict:
    completion = sum((row.get("usage") or {}).get("completion_tokens") or 0 for row in rows)
    reasoning = sum(
        ((row.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
        for row in rows
    )
    return {
        "completion_tokens": completion,
        "reasoning_tokens": reasoning,
        "visible_output_tokens": completion - reasoning,
    }


def response_cost(row: dict, label: str) -> float:
    value = row.get("cost_usd")
    if not isinstance(value, (int, float)):
        raise ValueError(f"{label} lacks numeric cost_usd")
    return float(value)


def load_high_artifacts(
    *,
    high_cap_dir,
    high_controls_dir,
    arm: str,
    max_cap_ids: list[str],
    control_ids: list[str],
    expected_model: str,
) -> tuple[dict[str, dict], dict[str, dict]]:
    cap_responses, cap_items, cap_model = acv.load_arm(
        high_cap_dir, arm, "high-reasoning cap arm"
    )
    control_responses, control_items, control_model = acv.load_arm(
        high_controls_dir, arm, "high-reasoning control arm"
    )
    if set(cap_responses) != set(max_cap_ids):
        raise ValueError(
            "high-reasoning cap responses do not exactly match max cap failures; "
            f"missing={sorted(set(max_cap_ids)-set(cap_responses))}, "
            f"extra={sorted(set(cap_responses)-set(max_cap_ids))}"
        )
    if set(cap_items) != set(max_cap_ids):
        raise ValueError("high-reasoning cap scored items do not exactly match max cap failures")
    if set(control_responses) != set(control_ids):
        raise ValueError(
            "high-reasoning control responses do not exactly match non-cap triggered tasks; "
            f"missing={sorted(set(control_ids)-set(control_responses))}, "
            f"extra={sorted(set(control_responses)-set(control_ids))}"
        )
    if set(control_items) != set(control_ids):
        raise ValueError("high-reasoning control scored items do not exactly match non-cap triggered tasks")
    if cap_model != expected_model or control_model != expected_model:
        raise ValueError(
            f"high-reasoning models {cap_model!r}/{control_model!r} do not match max codegen model {expected_model!r}"
        )
    responses = {**control_responses, **cap_responses}
    items = {**control_items, **cap_items}
    return responses, items


def analyze(
    *,
    cohort_path=DEFAULT_COHORT,
    values_dir=DEFAULT_VALUES_DIR,
    max_codegen_dir=DEFAULT_MAX_CODEGEN_DIR,
    high_cap_dir=DEFAULT_HIGH_CAP_DIR,
    high_controls_dir=DEFAULT_HIGH_CONTROLS_DIR,
    values_arm: str = "tuned",
    codegen_arm: str = "tuned",
) -> dict:
    base = acv.analyze(
        cohort_path=cohort_path,
        values_dir=values_dir,
        codegen_dir=max_codegen_dir,
        values_arm=values_arm,
        codegen_arm=codegen_arm,
    )
    cohort = acv.validated_cohort(cohort_path)
    cohort_rows = {str(row["id"]): row for row in cohort["tasks"]}
    validation_ids = list(base["cohort"]["validation_ids"])
    triggered_ids = list(base["trigger_summary"]["triggered_ids"])
    missing_output_ids = list(base["missing_output_only_counterfactual"]["triggered_ids"])
    missing_output_set = set(missing_output_ids)

    max_responses, max_items, max_model = acv.load_arm(
        max_codegen_dir, codegen_arm, "max-reasoning codegen arm"
    )
    max_cap_ids = cap_failure_ids(max_responses, triggered_ids)
    max_cap_set = set(max_cap_ids)
    control_ids = [tid for tid in triggered_ids if tid not in max_cap_set]
    high_responses, high_items = load_high_artifacts(
        high_cap_dir=high_cap_dir,
        high_controls_dir=high_controls_dir,
        arm=codegen_arm,
        max_cap_ids=max_cap_ids,
        control_ids=control_ids,
        expected_model=max_model,
    )
    high_cap_ids = cap_failure_ids(high_responses, triggered_ids)
    high_cap_set = set(high_cap_ids)

    def outcome_for(items, tid, graded_cells, label):
        return acv.outcome(items[tid], graded_cells, f"{label} item {tid}")

    per_task = {}
    for tid in triggered_ids:
        graded_cells = int(cohort_rows[tid]["graded_cells"])
        max_correct, max_pass = outcome_for(max_items, tid, graded_cells, "max codegen")
        high_correct, high_pass = outcome_for(high_items, tid, graded_cells, "high codegen")
        max_cap = tid in max_cap_set
        high_cap = tid in high_cap_set
        max_cost = response_cost(max_responses[tid], f"max response {tid}")
        high_cost = response_cost(high_responses[tid], f"high response {tid}")
        rows = {
            "max_only": {
                "correct": max_correct,
                "pass": max_pass,
                "status": max_items[tid].get("status"),
                "execution_status": max_responses[tid].get("execution_status"),
                "cost": max_cost,
                "invocations": ["max"],
                "selected_arm": "max",
            },
            "high_first": {
                "correct": high_correct,
                "pass": high_pass,
                "status": high_items[tid].get("status"),
                "execution_status": high_responses[tid].get("execution_status"),
                "cost": high_cost,
                "invocations": ["high"],
                "selected_arm": "high",
            },
            "max_then_high": {
                "correct": high_correct if max_cap else max_correct,
                "pass": high_pass if max_cap else max_pass,
                "status": (high_items if max_cap else max_items)[tid].get("status"),
                "execution_status": (high_responses if max_cap else max_responses)[tid].get("execution_status"),
                "cost": max_cost + (high_cost if max_cap else 0.0),
                "invocations": ["max", "high"] if max_cap else ["max"],
                "selected_arm": "high" if max_cap else "max",
            },
            "high_then_max": {
                "correct": max_correct if high_cap else high_correct,
                "pass": max_pass if high_cap else high_pass,
                "status": (max_items if high_cap else high_items)[tid].get("status"),
                "execution_status": (max_responses if high_cap else high_responses)[tid].get("execution_status"),
                "cost": high_cost + (max_cost if high_cap else 0.0),
                "invocations": ["high", "max"] if high_cap else ["high"],
                "selected_arm": "max" if high_cap else "high",
            },
        }
        per_task[tid] = {
            "id": tid,
            "kind": cohort_rows[tid]["kind"],
            "graded_cells": graded_cells,
            "max_cap_failure": max_cap,
            "high_cap_failure": high_cap,
            "max": {
                "correct": max_correct,
                "pass": max_pass,
                "cost": max_cost,
                "execution_status": max_responses[tid].get("execution_status"),
                "finish_reason": max_responses[tid].get("finish_reason"),
            },
            "high": {
                "correct": high_correct,
                "pass": high_pass,
                "cost": high_cost,
                "execution_status": high_responses[tid].get("execution_status"),
                "finish_reason": high_responses[tid].get("finish_reason"),
            },
            "strategies": rows,
        }

    values_rows = {row["id"]: row for row in base["tasks"]}
    strategy_results = {}
    for strategy in STRATEGIES:
        codegen_rows = []
        broad_rows = []
        narrow_rows = []
        broad_codegen_cost = 0.0
        narrow_codegen_cost = 0.0
        selected_responses_for_tokens = []
        for tid in validation_ids:
            cohort_row = cohort_rows[tid]
            graded_cells = int(cohort_row["graded_cells"])
            base_row = values_rows[tid]
            if tid in set(triggered_ids):
                selected = per_task[tid]["strategies"][strategy]
                correct = selected["correct"]
                passed = selected["pass"]
                cost = selected["cost"]
                broad_codegen_cost += cost
                selected_responses_for_tokens.append(
                    high_responses[tid]
                    if selected["selected_arm"] == "high"
                    else max_responses[tid]
                )
                codegen_rows.append(
                    {"graded_cells": graded_cells, "correct": correct, "pass": passed}
                )
            else:
                correct = base_row["values_correct"]
                passed = base_row["values_pass"]
                cost = 0.0
            broad_rows.append({"graded_cells": graded_cells, "correct": correct, "pass": passed})

            if tid in missing_output_set:
                selected = per_task[tid]["strategies"][strategy]
                narrow_correct = selected["correct"]
                narrow_pass = selected["pass"]
                narrow_codegen_cost += selected["cost"]
            else:
                narrow_correct = base_row["values_correct"]
                narrow_pass = base_row["values_pass"]
            narrow_rows.append(
                {"graded_cells": graded_cells, "correct": narrow_correct, "pass": narrow_pass}
            )

        values_cost = base["cost_and_latency"]["values_cost_usd"]
        if not isinstance(values_cost, (int, float)):
            raise ValueError("base analysis lacks numeric values cost")
        broad_summary = acv.summarize_selection(broad_rows)
        narrow_summary = acv.summarize_selection(narrow_rows)
        strategy_results[strategy] = {
            "codegen_on_triggered": {
                **acv.summarize_selection(codegen_rows),
                "pass_ids": [
                    tid
                    for tid in triggered_ids
                    if per_task[tid]["strategies"][strategy]["pass"]
                ],
                "output_written": sum(
                    1
                    for tid in triggered_ids
                    if per_task[tid]["strategies"][strategy]["execution_status"] == "output_written"
                ),
                "cost_usd": broad_codegen_cost,
                **usage_totals(selected_responses_for_tokens),
            },
            "broad_values_first_cascade": {
                **broad_summary,
                "pass_ids": [
                    tid
                    for tid, row in zip(validation_ids, broad_rows)
                    if row["pass"]
                ],
                "total_cost_usd": values_cost + broad_codegen_cost,
            },
            "narrow_missing_output_values_first_cascade": {
                **narrow_summary,
                "pass_ids": [
                    tid
                    for tid, row in zip(validation_ids, narrow_rows)
                    if row["pass"]
                ],
                "total_cost_usd": values_cost + narrow_codegen_cost,
            },
        }

    return {
        "schema": SCHEMA,
        "inputs": {
            "cohort": str(cohort_path),
            "values_dir": str(values_dir),
            "max_codegen_dir": str(max_codegen_dir),
            "high_cap_dir": str(high_cap_dir),
            "high_controls_dir": str(high_controls_dir),
            "values_arm": values_arm,
            "codegen_arm": codegen_arm,
            "model": max_model,
        },
        "coverage": {
            "validation_ids": validation_ids,
            "triggered_ids": triggered_ids,
            "missing_output_trigger_ids": missing_output_ids,
            "max_cap_failure_ids": max_cap_ids,
            "high_cap_failure_ids": high_cap_ids,
            "high_control_ids": control_ids,
        },
        "strategies": strategy_results,
        "tasks": [per_task[tid] for tid in triggered_ids],
        "caveats": [
            "This analysis recombines already generated and already scored outputs; it performs no inference.",
            "Sequential fallback costs include both the first decode attempt and any deterministic contract-triggered second attempt.",
            "Token totals report the final selected response, not all attempts in a sequential fallback; cost is the authoritative invocation-cost measure.",
            "The 13-task triggered cohort is small and hard-selected; these are mechanism-selection results, not holdout confirmation.",
        ],
    }


def write_analysis(result: dict, out_path=DEFAULT_OUT) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return out_path


def print_summary(result: dict) -> None:
    print("Codegen decode-strategy analysis (zero spend; no network calls):")
    for name in STRATEGIES:
        row = result["strategies"][name]
        cg = row["codegen_on_triggered"]
        broad = row["broad_values_first_cascade"]
        print(
            f"  {name}: codegen {cg['passes']}/{cg['tasks']} pass, "
            f"cell_accuracy={cg['cell_accuracy']}, cost={cg['cost_usd']}; "
            f"broad cascade {broad['passes']}/{broad['tasks']} pass, "
            f"cell_accuracy={broad['cell_accuracy']}, total_cost={broad['total_cost_usd']}"
        )


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", default=str(DEFAULT_COHORT))
    parser.add_argument("--values-dir", default=str(DEFAULT_VALUES_DIR))
    parser.add_argument("--max-codegen-dir", default=str(DEFAULT_MAX_CODEGEN_DIR))
    parser.add_argument("--high-cap-dir", default=str(DEFAULT_HIGH_CAP_DIR))
    parser.add_argument("--high-controls-dir", default=str(DEFAULT_HIGH_CONTROLS_DIR))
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
            max_codegen_dir=args.max_codegen_dir,
            high_cap_dir=args.high_cap_dir,
            high_controls_dir=args.high_controls_dir,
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
