"""Combine codegen decode-fallback artifacts without new inference.

The base inputs are already generated and already scored cascade-validation
artifacts. The fallback input is a second already generated codegen arm for the
tasks whose base codegen response exhausted the output contract budget. This
script performs no model calls and no golden-workbook reads; it only validates
artifact coverage and recombines deterministic per-cell scorer outputs.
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

SCHEMA = "codegen-decode-fallback-analysis-v1"
DEFAULT_COHORT = acv.DEFAULT_COHORT
DEFAULT_VALUES_DIR = acv.DEFAULT_VALUES_DIR
DEFAULT_CODEGEN_DIR = acv.DEFAULT_CODEGEN_DIR
DEFAULT_FALLBACK_DIR = ROOT / "data" / "eval" / "fireworks_codegen_reasoning_high_cap_v1"
DEFAULT_OUT = (
    ROOT
    / "data"
    / "validation"
    / "cascade_values_excluded_train_v1"
    / "decode_fallback_high_analysis.json"
)


def cap_failure_ids(codegen_responses: dict[str, dict], triggered_ids: list[str]) -> list[str]:
    """Return triggered tasks whose base response exhausted the contract budget.

    The selector deliberately requires both finish_reason=length and no usable
    output. A long but valid script is not a cap-recovery candidate, and a
    post-contract execution failure is a different failure class.
    """
    ids = []
    for tid in triggered_ids:
        row = codegen_responses[tid]
        if row.get("finish_reason") == "length" and not row.get("output"):
            ids.append(tid)
    return ids


def analyze(
    *,
    cohort_path=DEFAULT_COHORT,
    values_dir=DEFAULT_VALUES_DIR,
    codegen_dir=DEFAULT_CODEGEN_DIR,
    fallback_dir=DEFAULT_FALLBACK_DIR,
    values_arm: str = "tuned",
    codegen_arm: str = "tuned",
    fallback_arm: str = "tuned",
) -> dict:
    base = acv.analyze(
        cohort_path=cohort_path,
        values_dir=values_dir,
        codegen_dir=codegen_dir,
        values_arm=values_arm,
        codegen_arm=codegen_arm,
    )
    cohort = acv.validated_cohort(cohort_path)
    cohort_rows = {str(row["id"]): row for row in cohort["tasks"]}
    triggered_ids = list(base["trigger_summary"]["triggered_ids"])

    codegen_responses, _codegen_items, codegen_model = acv.load_arm(
        codegen_dir, codegen_arm, "codegen arm"
    )
    fallback_ids = cap_failure_ids(codegen_responses, triggered_ids)
    fallback_set = set(fallback_ids)

    fallback_responses, fallback_items, fallback_model = acv.load_arm(
        fallback_dir, fallback_arm, "decode fallback arm"
    )
    if set(fallback_responses) != fallback_set:
        missing = sorted(fallback_set - set(fallback_responses))
        extra = sorted(set(fallback_responses) - fallback_set)
        raise ValueError(
            "decode fallback responses do not exactly match the base cap-failure set; "
            f"missing={missing[:8]}, extra={extra[:8]}"
        )
    if set(fallback_items) != fallback_set:
        raise ValueError("decode fallback scored items do not exactly match the cap-failure set")
    if fallback_model != codegen_model:
        raise ValueError(
            f"decode fallback model {fallback_model!r} does not match base codegen model {codegen_model!r}"
        )

    rows = []
    for base_row in base["tasks"]:
        tid = base_row["id"]
        graded_cells = int(cohort_rows[tid]["graded_cells"])
        row = dict(base_row)
        row["decode_fallback_applied"] = tid in fallback_set
        row["decode_fallback_status"] = None
        row["decode_fallback_correct"] = None
        row["decode_fallback_pass"] = None
        row["decode_fallback_cascade_correct"] = base_row["cascade_correct"]
        row["decode_fallback_cascade_pass"] = base_row["cascade_pass"]
        if tid in fallback_set:
            correct, passed = acv.outcome(
                fallback_items[tid], graded_cells, f"decode fallback item {tid}"
            )
            row["decode_fallback_status"] = fallback_items[tid].get("status")
            row["decode_fallback_correct"] = correct
            row["decode_fallback_pass"] = passed
            row["decode_fallback_cascade_correct"] = correct
            row["decode_fallback_cascade_pass"] = passed
        rows.append(row)

    fallback_response_rows = [fallback_responses[tid] for tid in fallback_ids]
    fallback_cost = acv.numeric_sum_empty_zero(fallback_response_rows, "cost_usd")
    base_total_cost = base["cost_and_latency"]["total_cost_usd"]
    total_cost = (
        base_total_cost + fallback_cost
        if base_total_cost is not None and fallback_cost is not None
        else None
    )
    fallback_rows = [
        {
            "graded_cells": row["graded_cells"],
            "correct": row["decode_fallback_correct"] or 0,
            "pass": bool(row["decode_fallback_pass"]),
        }
        for row in rows
        if row["decode_fallback_applied"]
    ]
    cascade_rows = [
        {
            "graded_cells": row["graded_cells"],
            "correct": row["decode_fallback_cascade_correct"],
            "pass": row["decode_fallback_cascade_pass"],
        }
        for row in rows
    ]
    summary = acv.summarize_selection(cascade_rows)
    base_summary = base["cascade"]
    added_passes = summary["passes"] - base_summary["passes"]

    # The broad trigger is not the only candidate values-first rule. The
    # narrower missing-output-only rule avoids positive missing-cell triggers;
    # compute the same decode-fallback recombination under that rule because a
    # cap-failure task such as 194-19 is reachable only under the broad rule.
    missing_output_ids = list(base["missing_output_only_counterfactual"]["triggered_ids"])
    missing_output_set = set(missing_output_ids)
    narrow_fallback_rows = []
    narrow_fallback_response_rows = []
    positive_missing_rows = []
    for row in rows:
        tid = row["id"]
        in_narrow_trigger = tid in missing_output_set
        if in_narrow_trigger:
            narrow_base_correct = row["codegen_correct"] or 0
            narrow_base_pass = bool(row["codegen_pass"])
        else:
            narrow_base_correct = row["values_correct"]
            narrow_base_pass = row["values_pass"]
        use_fallback = in_narrow_trigger and tid in fallback_set
        if use_fallback:
            narrow_correct = row["decode_fallback_correct"] or 0
            narrow_pass = bool(row["decode_fallback_pass"])
            narrow_fallback_response_rows.append(fallback_responses[tid])
        else:
            narrow_correct = narrow_base_correct
            narrow_pass = narrow_base_pass
        narrow_fallback_rows.append(
            {
                "graded_cells": row["graded_cells"],
                "correct": narrow_correct,
                "pass": narrow_pass,
            }
        )
        if row["triggered"] and not in_narrow_trigger:
            fallback_correct = row["decode_fallback_correct"]
            fallback_pass = row["decode_fallback_pass"]
            positive_missing_rows.append(
                {
                    "id": tid,
                    "graded_cells": row["graded_cells"],
                    "values_correct": row["values_correct"],
                    "values_pass": row["values_pass"],
                    "base_codegen_correct": row["codegen_correct"] or 0,
                    "base_codegen_pass": bool(row["codegen_pass"]),
                    "decode_fallback_correct": (
                        fallback_correct if fallback_correct is not None else row["codegen_correct"] or 0
                    ),
                    "decode_fallback_pass": (
                        bool(fallback_pass) if fallback_pass is not None else bool(row["codegen_pass"])
                    ),
                    "decode_fallback_applied": tid in fallback_set,
                }
            )
    narrow_fallback_cost = acv.numeric_sum_empty_zero(
        narrow_fallback_response_rows, "cost_usd"
    )
    narrow_base_cost = base["missing_output_only_counterfactual"]["total_cost_usd"]
    narrow_total_cost = (
        narrow_base_cost + narrow_fallback_cost
        if narrow_base_cost is not None and narrow_fallback_cost is not None
        else None
    )
    narrow_summary = acv.summarize_selection(narrow_fallback_rows)

    return {
        "schema": SCHEMA,
        "base_analysis": {
            "schema": base["schema"],
            "cohort_sha256": base["cohort"]["cohort_sha256"],
            "trigger": base["trigger"],
        },
        "inputs": {
            "cohort": str(cohort_path),
            "values_dir": str(values_dir),
            "codegen_dir": str(codegen_dir),
            "fallback_dir": str(fallback_dir),
            "values_arm": values_arm,
            "codegen_arm": codegen_arm,
            "fallback_arm": fallback_arm,
            "codegen_model": codegen_model,
            "fallback_model": fallback_model,
        },
        "decode_fallback_trigger": {
            "rule": "base codegen finish_reason=length and no usable output",
            "count": len(fallback_ids),
            "ids": fallback_ids,
        },
        "fallback_on_cap_failures": acv.summarize_selection(fallback_rows),
        "base_cascade": base_summary,
        "decode_fallback_cascade": summary,
        "deltas": {
            "passes_decode_fallback_minus_base_cascade": added_passes,
            "pass_rate_decode_fallback_minus_base_cascade": acv.rounded(
                summary["pass_rate"] - base_summary["pass_rate"]
            ),
            "cell_accuracy_decode_fallback_minus_base_cascade": acv.rounded(
                summary["cell_accuracy"] - base_summary["cell_accuracy"]
            ),
            "added_correct_cells": summary["correct_cells"] - base_summary["correct_cells"],
        },
        "narrow_missing_output_decode_fallback_counterfactual": {
            **narrow_summary,
            "values_triggered_count": len(missing_output_ids),
            "values_triggered_ids": missing_output_ids,
            "decode_fallback_applied_ids": [
                tid for tid in fallback_ids if tid in missing_output_set
            ],
            "decode_fallback_additional_cost_usd": narrow_fallback_cost,
            "total_cost_usd": narrow_total_cost,
            "note": (
                "Counterfactual recombination using codegen only when values produced "
                "no workbook, then high-reasoning decode fallback only for reachable "
                "base cap failures; not a separate run."
            ),
        },
        "positive_missing_cell_trigger_decomposition": positive_missing_rows,
        "cost": {
            "base_cascade_cost_usd": base_total_cost,
            "decode_fallback_additional_cost_usd": fallback_cost,
            "decode_fallback_total_cost_usd": total_cost,
            "marginal_fallback_cost_per_added_pass_usd": (
                acv.rounded(fallback_cost / added_passes, 8)
                if added_passes > 0 and fallback_cost is not None
                else None
            ),
            "note": (
                "The fallback cost is additional to the base max-reasoning codegen "
                "requests because the fallback would be invoked only after those "
                "base requests failed the output contract."
            ),
        },
        "tasks": rows,
        "caveats": [
            "This analysis recombines already generated and already scored outputs; it performs no inference.",
            "The fallback selector is deterministic inference-time evidence: base finish_reason=length with no usable output.",
            "Only three cap-failure tasks are present, so the dose-response result is mechanism evidence rather than a validated population estimate.",
            "The cohort remains a hard, nonrandom remainder enriched for tasks the codegen teacher failed to solve.",
        ],
    }


def write_analysis(result: dict, out_path=DEFAULT_OUT) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return out_path


def print_summary(result: dict) -> None:
    print("Codegen decode-fallback analysis (zero spend; no network calls):")
    print(
        f"  cap failures: {result['decode_fallback_trigger']['count']} "
        f"({','.join(result['decode_fallback_trigger']['ids'])})"
    )
    print(
        "  base cascade: "
        f"{result['base_cascade']['passes']}/{result['base_cascade']['tasks']} pass, "
        f"cell_accuracy={result['base_cascade']['cell_accuracy']}"
    )
    print(
        "  decode-fallback cascade: "
        f"{result['decode_fallback_cascade']['passes']}/{result['decode_fallback_cascade']['tasks']} pass, "
        f"cell_accuracy={result['decode_fallback_cascade']['cell_accuracy']}"
    )
    print(f"  total cost: {result['cost']['decode_fallback_total_cost_usd']}")


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", default=str(DEFAULT_COHORT))
    parser.add_argument("--values-dir", default=str(DEFAULT_VALUES_DIR))
    parser.add_argument("--codegen-dir", default=str(DEFAULT_CODEGEN_DIR))
    parser.add_argument("--fallback-dir", default=str(DEFAULT_FALLBACK_DIR))
    parser.add_argument("--values-arm", default="tuned")
    parser.add_argument("--codegen-arm", default="tuned")
    parser.add_argument("--fallback-arm", default="tuned")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        result = analyze(
            cohort_path=args.cohort,
            values_dir=args.values_dir,
            codegen_dir=args.codegen_dir,
            fallback_dir=args.fallback_dir,
            values_arm=args.values_arm,
            codegen_arm=args.codegen_arm,
            fallback_arm=args.fallback_arm,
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
