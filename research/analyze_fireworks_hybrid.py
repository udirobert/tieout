"""Zero-spend hybrid reanalysis of existing Fireworks values/codegen evals.

This combines already-generated, already-scored holdout artifacts. It makes no
network calls and reads no additional golden workbook contents beyond the
per-item scorer outputs already present in those artifacts. The routing rule is
the pre-registered metadata-only `sheet-or-large` rule recorded by the codegen
evaluation config.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_VALUES_DIR = ROOT / "data" / "eval" / "fireworks_values_holdout_v1"
DEFAULT_CODEGEN_DIR = ROOT / "data" / "eval" / "fireworks_codegen_holdout_v1"
DEFAULT_OUT_DIR = ROOT / "data" / "eval" / "fireworks_hybrid_reanalysis_v1"


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def load_arm(eval_dir: Path, arm: str) -> dict:
    arm_dir = eval_dir / arm
    scored = read_json(arm_dir / "scored_items.json")
    responses = read_jsonl(arm_dir / "responses.jsonl")
    items = scored["items"]
    return {
        "items_list": items,
        "items": {row["id"]: row for row in items},
        "responses": {row["id"]: row for row in responses},
        "summary": scored["summary"],
    }


def passed(item: dict) -> bool:
    return item.get("status") == "graded" and bool(item.get("pass"))


def exact_sign_test_p(count_a: int, count_b: int) -> float | None:
    n = count_a + count_b
    if n == 0:
        return None
    k = min(count_a, count_b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, 2 * tail)


def summarize(rows: list[dict]) -> dict:
    total_cells = sum(row.get("cells") or 0 for row in rows)
    correct = sum(row.get("correct") or 0 for row in rows)
    passes = sum(passed(row) for row in rows)

    def rate(kind: str) -> float | None:
        subset = [row for row in rows if str(row.get("type", "")).startswith(kind)]
        if not subset:
            return None
        return round(sum(passed(row) for row in subset) / len(subset), 4)

    return {
        "items": len(rows),
        "pass_count": passes,
        "pass_rate": round(passes / len(rows), 4) if rows else None,
        "correct_cells": correct,
        "total_cells": total_cells,
        "cell_accuracy": round(correct / total_cells, 4) if total_cells else None,
        "pass_rate_cell_level": rate("Cell"),
        "pass_rate_sheet_level": rate("Sheet"),
    }


def row_copy(item: dict, source: str) -> dict:
    row = dict(item)
    row["source"] = source
    return row


def response_cost(arm_data: dict, task_id: str) -> float:
    return float((arm_data["responses"].get(task_id) or {}).get("cost_usd") or 0.0)


def response_latency_ms(arm_data: dict, task_id: str) -> float:
    return float((arm_data["responses"].get(task_id) or {}).get("latency_ms") or 0.0)


def should_fallback(values_response: dict, trigger: str) -> bool:
    if trigger == "missing_output":
        return not bool(values_response.get("output"))
    if trigger == "missing_or_missing_cells":
        return not bool(values_response.get("output")) or bool(
            values_response.get("coverage_missing_cells")
        )
    raise ValueError(f"unknown fallback trigger {trigger}")


def validate_inputs(values: dict, codegen: dict, values_config: dict, codegen_config: dict) -> dict:
    errors = []
    if values_config.get("split_hash") != codegen_config.get("split_hash"):
        errors.append("values/codegen split hashes differ")
    values_ids = {arm: set(data["items"]) for arm, data in values.items()}
    codegen_ids = {arm: set(data["items"]) for arm, data in codegen.items()}
    if len(set(map(frozenset, values_ids.values()))) != 1:
        errors.append("values arms cover different task IDs")
    if len(set(map(frozenset, codegen_ids.values()))) != 1:
        errors.append("codegen arms cover different task IDs")
    selected = list((codegen_config.get("selection") or {}).get("selected_ids") or [])
    if set(selected) != next(iter(codegen_ids.values())):
        errors.append("codegen scored IDs do not match eval_config selected_ids")
    if not set(selected).issubset(next(iter(values_ids.values()))):
        errors.append("codegen selected IDs are not all present in values results")
    for arm in values:
        for tid in selected:
            if tid not in codegen["base"]["items"]:
                continue
            values_cells = values[arm]["items"][tid].get("cells")
            codegen_cells = codegen["base"]["items"][tid].get("cells")
            if values_cells != codegen_cells:
                errors.append(f"cell count mismatch for {tid}: values={values_cells} codegen={codegen_cells}")
    if errors:
        raise ValueError("; ".join(errors[:12]))
    return {
        "values_task_count": len(next(iter(values_ids.values()))),
        "codegen_task_count": len(selected),
        "split_hash": values_config.get("split_hash"),
        "selected_ids_config_order": selected,
        "cell_counts_consistent": True,
    }


def paired_counts(reference_rows: list[dict], rows: list[dict]) -> dict:
    counts = {"both_pass": 0, "reference_only": 0, "strategy_only": 0, "neither": 0}
    for ref, row in zip(reference_rows, rows, strict=True):
        if passed(ref) and passed(row):
            counts["both_pass"] += 1
        elif passed(ref):
            counts["reference_only"] += 1
        elif passed(row):
            counts["strategy_only"] += 1
        else:
            counts["neither"] += 1
    counts["mcnemar_p"] = exact_sign_test_p(counts["reference_only"], counts["strategy_only"])
    return counts


def evaluate_strategy(
    name: str,
    kind: str,
    ids: list[str],
    selected: set[str],
    values: dict,
    codegen: dict,
    values_arm: str,
    codegen_arm: str | None,
    trigger: str | None = None,
) -> tuple[list[dict], dict]:
    rows = []
    codegen_used = []
    total_cost = 0.0
    total_latency_ms = 0.0
    for tid in ids:
        use_codegen = False
        if kind == "route":
            use_codegen = tid in selected
        elif kind == "fallback":
            response = values[values_arm]["responses"].get(tid) or {}
            use_codegen = tid in selected and should_fallback(response, trigger or "")
        if use_codegen:
            rows.append(row_copy(codegen[codegen_arm]["items"][tid], f"codegen_{codegen_arm}"))
            codegen_used.append(tid)
        else:
            rows.append(row_copy(values[values_arm]["items"][tid], f"values_{values_arm}"))

    if kind == "values":
        total_cost = sum(response_cost(values[values_arm], tid) for tid in ids)
        total_latency_ms = sum(response_latency_ms(values[values_arm], tid) for tid in ids)
        cost_model = "one values-arm request per task"
    elif kind == "route":
        total_cost = sum(
            response_cost(codegen[codegen_arm], tid) if tid in selected else response_cost(values[values_arm], tid)
            for tid in ids
        )
        total_latency_ms = sum(
            response_latency_ms(codegen[codegen_arm], tid) if tid in selected else response_latency_ms(values[values_arm], tid)
            for tid in ids
        )
        cost_model = "one routed request per task"
    else:
        total_cost = sum(response_cost(values[values_arm], tid) for tid in ids)
        total_cost += sum(response_cost(codegen[codegen_arm], tid) for tid in codegen_used)
        total_latency_ms = 0.0
        for tid in ids:
            total_latency_ms += response_latency_ms(values[values_arm], tid)
            if tid in codegen_used:
                total_latency_ms += response_latency_ms(codegen[codegen_arm], tid)
        cost_model = "sequential values-first requests; codegen only for triggered fallback tasks"

    metadata = {
        "name": name,
        "kind": kind,
        "values_arm": values_arm,
        "codegen_arm": codegen_arm,
        "fallback_trigger": trigger,
        "codegen_task_count": len(codegen_used),
        "codegen_task_ids": codegen_used,
        "usage_derived_cost_usd": round(total_cost, 8),
        "cost_model": cost_model,
        "mean_sequential_latency_s": round(total_latency_ms / len(ids) / 1000, 3) if ids else None,
    }
    return rows, metadata


def analyze(values_dir: Path, codegen_dir: Path) -> dict:
    values_config = read_json(values_dir / "eval_config.json")
    codegen_config = read_json(codegen_dir / "eval_config.json")
    values = {arm: load_arm(values_dir, arm) for arm in ("base", "tuned")}
    codegen = {arm: load_arm(codegen_dir, arm) for arm in ("base", "tuned")}
    integrity = validate_inputs(values, codegen, values_config, codegen_config)

    selected_ids = integrity["selected_ids_config_order"]
    selected = set(selected_ids)
    ids = [row["id"] for row in values["base"]["items_list"]]
    complement_ids = [tid for tid in ids if tid not in selected]

    strategies = {}
    rows_by_strategy = {}
    for arm in ("base", "tuned"):
        name = f"values_{arm}_all"
        rows, meta = evaluate_strategy(name, "values", ids, selected, values, codegen, arm, None)
        rows_by_strategy[name] = rows
        strategies[name] = meta

    for values_arm in ("base", "tuned"):
        for codegen_arm in ("base", "tuned"):
            name = f"route_values_{values_arm}__codegen_{codegen_arm}"
            rows, meta = evaluate_strategy(
                name, "route", ids, selected, values, codegen, values_arm, codegen_arm
            )
            rows_by_strategy[name] = rows
            strategies[name] = meta
            for trigger in ("missing_output", "missing_or_missing_cells"):
                name = f"fallback_{trigger}_values_{values_arm}__codegen_{codegen_arm}"
                rows, meta = evaluate_strategy(
                    name, "fallback", ids, selected, values, codegen, values_arm, codegen_arm, trigger
                )
                rows_by_strategy[name] = rows
                strategies[name] = meta

    reference = rows_by_strategy["values_tuned_all"]
    for name, rows in rows_by_strategy.items():
        meta = strategies[name]
        meta["summary"] = summarize(rows)
        meta["selected_summary"] = summarize([row for row in rows if row["id"] in selected])
        meta["complement_summary"] = summarize([row for row in rows if row["id"] not in selected])
        pass_count = meta["summary"]["pass_count"]
        cost = meta["usage_derived_cost_usd"]
        meta["usage_derived_cost_per_pass_usd"] = round(cost / pass_count, 8) if pass_count else None
        meta["paired_vs_values_tuned_all"] = paired_counts(reference, rows)
        meta["delta_vs_values_tuned_all"] = {
            "pass_count": pass_count - summarize(reference)["pass_count"],
            "cell_accuracy": round(
                (meta["summary"]["cell_accuracy"] or 0) - (summarize(reference)["cell_accuracy"] or 0), 4
            ),
            "usage_derived_cost_usd": round(
                cost - strategies["values_tuned_all"]["usage_derived_cost_usd"], 8
            ),
        }

    vt = values["tuned"]["items"]
    ct = codegen["tuned"]["items"]
    complementarity = {"both_pass": 0, "values_only": 0, "codegen_only": 0, "neither": 0}
    for tid in selected_ids:
        vpass = passed(vt[tid])
        cpass = passed(ct[tid])
        if vpass and cpass:
            complementarity["both_pass"] += 1
        elif vpass:
            complementarity["values_only"] += 1
        elif cpass:
            complementarity["codegen_only"] += 1
        else:
            complementarity["neither"] += 1
    complementarity["union_pass_count"] = (
        complementarity["both_pass"] + complementarity["values_only"] + complementarity["codegen_only"]
    )

    return {
        "description": "zero-spend combination of existing values/codegen scored artifacts; no new inference",
        "inputs": {
            "values_dir": str(values_dir),
            "codegen_dir": str(codegen_dir),
            "values_prompt_hash": values_config.get("prompts_sha256"),
            "codegen_prompt_hash": codegen_config.get("prompts_sha256"),
        },
        "integrity": integrity,
        "routing": {
            "rule": codegen_config.get("target_rule"),
            "large_cell_threshold": codegen_config.get("large_cell_threshold"),
            "selected_count": len(selected_ids),
            "complement_count": len(complement_ids),
            "selected_ids": selected_ids,
        },
        "tuned_values_vs_tuned_codegen_selected_pass_discordance": complementarity,
        "strategies": strategies,
        "caveats": [
            "Hybrid route/fallback rows are combinations of previously scored deterministic outputs, not newly generated outputs.",
            "Fallback rules use only inference-time contract evidence: missing output or omitted required graded cells. They do not use goldens to choose an output.",
            "The missing-or-missing-cells fallback was formulated after inspecting aggregate results, so it is hypothesis-generating and needs train-only validation or a fresh pre-registered confirmation.",
            "Codegen cost rows omit the small uncertain duplicate-request cost caused by the evaluator crash documented in the codegen evaluation; the effect is small relative to the differences here.",
        ],
    }


def print_report(result: dict) -> None:
    print("strategy                                                        pass  cell_acc   cost  cg_tasks  dpass_vs_vt")
    for name, meta in result["strategies"].items():
        summary = meta["summary"]
        print(
            f"{name:<63} {summary['pass_count']:>4} {summary['cell_accuracy']:>9} "
            f"{meta['usage_derived_cost_usd']:>7.4f} {meta['codegen_task_count']:>8} "
            f"{meta['delta_vs_values_tuned_all']['pass_count']:>11}"
        )
    print("tuned values/codegen selected discordance:", result["tuned_values_vs_tuned_codegen_selected_pass_discordance"])


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--values-dir", type=Path, default=DEFAULT_VALUES_DIR)
    parser.add_argument("--codegen-dir", type=Path, default=DEFAULT_CODEGEN_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        result = analyze(args.values_dir, args.codegen_dir)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        path = args.out_dir / "analysis.json"
        path.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
        print_report(result)
        print(f"wrote {path}")
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
