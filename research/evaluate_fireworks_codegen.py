"""Paired codegen holdout evaluation for Fireworks GLM/LoRA models.

Dry-run by default. `--execute` is required before any inference request. The
evaluation uses frozen task inputs, executes at most one statically validated
script per response in the harness sandbox, and reads goldens only when local
scoring begins after generation. There is no repair loop, retry of content, or
use of holdout outcomes to alter prompts or selection.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
HARNESS = REPO / "harness"
for path in (str(ROOT), str(HARNESS)):
    if path not in sys.path:
        sys.path.insert(0, path)

import openai

import evaluate_fireworks_values as shared
import sb_split
from build_sft_clean import expected_kind
from codegen_sft import (
    CODEGEN_INPUT_CONTRACT,
    CODEGEN_OUTPUT_CONTRACT,
    DEFAULT_MAX_SCRIPT_CHARS,
    canonical_codegen_input,
    canonical_script_completion,
    graded_cell_count,
    output_graded_values,
)
from evaluate import score
from executor import run_snippet
from sb import load_dataset
from verifier import postcheck_soffice, sanity_check

DEFAULT_BASE_MODEL = "accounts/fireworks/models/glm-5p3-flash"
DEFAULT_TUNED_MODEL = "accounts/papajams/models/tieout-sb-codegen-300100-20261215"
DEFAULT_OUT_DIR = ROOT / "data" / "eval" / "fireworks_codegen_holdout_v1"
FIREWORKS_BASE_URL = shared.FIREWORKS_BASE_URL

INPUT_USD_PER_MTOK = shared.INPUT_USD_PER_MTOK
CACHED_INPUT_USD_PER_MTOK = shared.CACHED_INPUT_USD_PER_MTOK
OUTPUT_USD_PER_MTOK = shared.OUTPUT_USD_PER_MTOK
GENERATION_RECORDS_FILENAME = "generation_records.jsonl"
DIAGNOSTIC_TAIL_CHARS = 1000


def diagnostic_tail(text: str, cap: int = DIAGNOSTIC_TAIL_CHARS) -> str:
    return text if len(text) <= cap else text[-cap:]


def reusable_generation_records(
    generation_rows: list[dict],
    completed_ids: set[str],
    prompts: dict[str, dict],
    arm: dict,
    args,
) -> dict[str, dict]:
    """Validate and index generated-but-not-yet-executed responses for resume.

    A generation row is reused only when every input-affecting field matches the
    current frozen plan. Ambiguous or stale rows fail closed before any new
    billed request rather than being silently regenerated or mixed into a run.
    """
    reusable: dict[str, dict] = {}
    problems = []
    for index, row in enumerate(generation_rows, start=1):
        tid = str(row.get("id") or "")
        label = f"row {index} ({tid or 'missing id'})"
        if not tid:
            problems.append(f"{label}: missing task id")
            continue
        if tid in completed_ids:
            continue
        if tid not in prompts:
            problems.append(f"{label}: task is outside the current selection")
            continue
        prompt_row = prompts[tid]
        expected = {
            "model": arm["model"],
            "prompt_sha256": prompt_row["sha256"],
            "input_contract": CODEGEN_INPUT_CONTRACT,
            "output_contract": CODEGEN_OUTPUT_CONTRACT,
            "temperature": args.temperature,
            "max_completion_tokens": args.max_completion_tokens,
            "reasoning_effort": args.reasoning_effort,
            "service_tier": args.service_tier,
        }
        mismatches = [
            f"{key}={row.get(key)!r} (expected {value!r})"
            for key, value in expected.items()
            if row.get(key) != value
        ]
        if row.get("status") != "completed":
            mismatches.append(f"status={row.get('status')!r} (expected 'completed')")
        if mismatches:
            problems.append(f"{label}: " + ", ".join(mismatches))
        elif tid in reusable:
            problems.append(f"{label}: duplicate unreconciled generation for task {tid}")
        else:
            reusable[tid] = row
    if problems:
        shown = "; ".join(problems[:5])
        extra = f"; and {len(problems) - 5} more" if len(problems) > 5 else ""
        raise RuntimeError(
            "unreconciled pre-execution generation records; use a fresh output directory "
            f"or inspect the artifact before spending more: {shown}{extra}"
        )
    return reusable


def arm_specs(args) -> list[dict]:
    available = {
        "base": {"key": "base", "model": args.base_model},
        "tuned": {"key": "tuned", "model": args.tuned_model},
    }
    selected = [part.strip() for part in args.arms.split(",") if part.strip()]
    unknown = sorted(set(selected) - set(available))
    if unknown:
        raise ValueError(f"unknown arms: {','.join(unknown)}; expected base,tuned")
    if not selected:
        raise ValueError("at least one arm is required")
    return [available[key] for key in selected]


def select_tasks(
    split_path,
    dataset_dir,
    *,
    part: str = "holdout",
    ids: str | None = None,
    target_rule: str = "sheet-or-large",
    large_cell_threshold: int = 100,
) -> tuple[list[dict], dict, dict]:
    """Select frozen tasks using only instruction metadata and answer ranges.

    The default `sheet-or-large` rule is the inference-time hybrid routing rule:
    all sheet-level tasks plus cell-level tasks whose declared answer range has
    more than `large_cell_threshold` graded cells. It uses no golden workbook.
    """
    if part not in ("train", "holdout"):
        raise ValueError("part must be train or holdout")
    if target_rule not in ("sheet-or-large", "sheet", "large-cell", "all"):
        raise ValueError("target_rule must be sheet-or-large, sheet, large-cell, or all")
    split = sb_split.load_verified_split(split_path, dataset_dir)
    split_ids = [str(tid) for tid in split[f"{part}_ids"]]
    tasks_by_id = {str(task["id"]): task for task in load_dataset(dataset_dir)}
    missing = [tid for tid in split_ids if tid not in tasks_by_id]
    if missing:
        raise ValueError(f"frozen split ids missing from dataset: {','.join(missing[:8])}")

    graded_counts = {tid: graded_cell_count(tasks_by_id[tid]) for tid in split_ids}
    def eligible(tid: str) -> bool:
        task = tasks_by_id[tid]
        kind = expected_kind(task.get("instruction_type", ""))
        if target_rule == "all":
            return True
        if target_rule == "sheet":
            return kind == "sheet-level"
        if target_rule == "large-cell":
            return kind == "cell-level" and graded_counts[tid] > large_cell_threshold
        return kind == "sheet-level" or graded_counts[tid] > large_cell_threshold

    eligible_ids = [tid for tid in split_ids if eligible(tid)]
    allowed = set(eligible_ids)
    if ids:
        requested = [tid.strip() for tid in ids.split(",") if tid.strip()]
        outside_part = sorted(set(requested) - set(split_ids))
        if outside_part:
            raise ValueError(f"ids outside the frozen {part} part: {','.join(outside_part)}")
        outside_rule = sorted(set(requested) - allowed)
        if outside_rule:
            raise ValueError(f"ids outside target rule {target_rule}: {','.join(outside_rule)}")
        requested_set = set(requested)
        selected_ids = [tid for tid in eligible_ids if tid in requested_set]
    else:
        selected_ids = eligible_ids

    metadata = {
        "target_rule": target_rule,
        "large_cell_threshold": large_cell_threshold,
        "part": part,
        "part_task_count": len(split_ids),
        "eligible_count": len(eligible_ids),
        "selected_count": len(selected_ids),
        "selected_ids": selected_ids,
        "selected_kind_counts": {
            "cell-level": sum(expected_kind(tasks_by_id[tid]["instruction_type"]) == "cell-level" for tid in selected_ids),
            "sheet-level": sum(expected_kind(tasks_by_id[tid]["instruction_type"]) == "sheet-level" for tid in selected_ids),
        },
        "selected_graded_cells": sum(graded_counts[tid] for tid in selected_ids),
    }
    return [tasks_by_id[tid] for tid in selected_ids], split, metadata


def render_prompts(tasks: list[dict]) -> dict[str, dict]:
    rendered = {}
    for task in tasks:
        system, prompt = canonical_codegen_input(task)
        rendered[task["id"]] = {
            "system": system,
            "prompt": prompt,
            "chars": len(system) + len(prompt),
            "sha256": shared.sha256_text(system + "\n" + prompt),
        }
    return rendered


def prompts_fingerprint(tasks: list[dict], prompts: dict[str, dict]) -> str:
    payload = "".join(
        f"{task['id']}\0{prompts[task['id']]['sha256']}\n" for task in tasks
    )
    return shared.sha256_text(payload)


def build_plan(tasks, prompts, arms, split, selection: dict, args) -> dict:
    estimate = shared.estimate_upper_bound(
        tasks,
        prompts,
        arms,
        max_completion_tokens=args.max_completion_tokens,
        contingency=args.cost_contingency,
    )
    return {
        "account": "papajams (resolved through FIREWORKS_API_KEY at execution)",
        "surface": "serverless chat completions; tuned adapter through SMI",
        "input_contract": CODEGEN_INPUT_CONTRACT,
        "output_contract": CODEGEN_OUTPUT_CONTRACT,
        "part": args.part,
        "target_rule": selection["target_rule"],
        "large_cell_threshold": selection["large_cell_threshold"],
        "task_count": len(tasks),
        "selection": selection,
        "task_ids_sha256": shared.sha256_text("\n".join(task["id"] for task in tasks)),
        "split_hash": split["split_hash"],
        "prompts_sha256": prompts_fingerprint(tasks, prompts),
        "arms": arms,
        "decoding": {
            "temperature": args.temperature,
            "max_completion_tokens": args.max_completion_tokens,
            "reasoning_effort": args.reasoning_effort,
            "service_tier": args.service_tier,
            "response_format": None,
            "repairs_or_retries_of_content": 0,
        },
        "concurrency": args.concurrency,
        "execution_concurrency": args.execution_concurrency,
        "script_char_cap": args.max_script_chars,
        "scoring": {
            "recalc": False,
            "outputs_scored": "only scripts satisfying the execution contract; sanity/postcheck failures remain scored workbooks",
        },
        "artifact_policy": {
            "pre_execution_generation_records": GENERATION_RECORDS_FILENAME,
            "diagnostic_tail_chars": DIAGNOSTIC_TAIL_CHARS,
            "execution_duration_recorded": True,
        },
        "rates_usd_per_mtok": {
            "input": INPUT_USD_PER_MTOK,
            "cached_input": CACHED_INPUT_USD_PER_MTOK,
            "output": OUTPUT_USD_PER_MTOK,
        },
        "estimate": estimate,
        "cost_ceiling_usd": args.cost_ceiling,
        "within_cost_ceiling": estimate["upper_cost_with_contingency_usd"] <= args.cost_ceiling,
    }


def print_plan(plan: dict) -> None:
    est = plan["estimate"]
    print("Fireworks paired codegen evaluation plan (dry run; no network calls):")
    print(f"  surface: {plan['surface']}")
    print(
        f"  part/tasks: {plan['part']} / {plan['task_count']} "
        f"({plan['target_rule']}; {plan['selection']['selected_kind_counts']})"
    )
    print(f"  split hash: {plan['split_hash']}")
    print(f"  prompts hash: {plan['prompts_sha256']}")
    for arm in plan["arms"]:
        print(f"  arm {arm['key']}: {arm['model']}")
    decoding = plan["decoding"]
    print(
        "  decoding: "
        f"temperature={decoding['temperature']} "
        f"max_completion_tokens={decoding['max_completion_tokens']} "
        f"reasoning_effort={decoding['reasoning_effort']} "
        f"service_tier={decoding['service_tier']} "
        "no JSON constraint, no repair"
    )
    print(f"  concurrency: {plan['concurrency']} API; {plan['execution_concurrency']} local script executions")
    print(
        "  conservative standard-rate upper bound: "
        f"${est['upper_cost_usd']:.3f} "
        f"(input<={est['input_upper_tokens']}, output<={est['output_upper_tokens']}); "
        f"with {est['contingency_fraction']:.0%} contingency "
        f"${est['upper_cost_with_contingency_usd']:.3f}"
    )
    print(f"  cost ceiling: ${plan['cost_ceiling_usd']:.2f}; within ceiling: {plan['within_cost_ceiling']}")


def process_response_record(record: dict, task: dict, arm_dir: Path, *, max_script_chars: int) -> dict:
    """Validate and execute one response; mutate and return the record."""
    content = record.get("content") or ""
    canonical, code, contract_error = canonical_script_completion(content, max_chars=max_script_chars)
    record["script_static_valid"] = contract_error is None
    record["script_static_error"] = contract_error
    record["contract_exact"] = contract_error is None and canonical == content.strip()
    if contract_error is not None:
        record["execution_status"] = "rejected_contract"
        return record

    record["script_sha256"] = shared.sha256_text(code)
    record["script_chars"] = len(code)
    out_path = arm_dir / "outputs" / f"{task['id']}.xlsx"
    out_path.unlink(missing_ok=True)
    result = run_snippet(code, task["init_xlsx"], str(out_path))
    stdout = str(result.get("stdout") or "")
    stderr = str(result.get("stderr") or "")
    record["executor_ok"] = bool(result.get("ok"))
    record["executor_error"] = result.get("error")
    record["execution_duration_ms"] = result.get("duration_ms")
    record["stdout_chars"] = len(stdout)
    record["stdout_sha256"] = shared.sha256_text(stdout) if stdout else None
    record["stdout_tail"] = diagnostic_tail(stdout)
    record["stderr_chars"] = len(stderr)
    record["stderr_sha256"] = shared.sha256_text(stderr) if stderr else None
    record["stderr_tail"] = diagnostic_tail(stderr)
    summary_lines = [line for line in stdout.splitlines() if "SUMMARY_JSON=" in line]
    record["summary_line_count"] = len(summary_lines)
    summary = result.get("summary")
    record["summary_status"] = summary.get("status") if isinstance(summary, dict) else None

    if not result.get("ok"):
        record["execution_status"] = "execution_failed"
        return record
    if len(summary_lines) != 1:
        record["execution_status"] = "summary_line_count"
        return record
    if not isinstance(summary, dict) or summary.get("status") != "ok":
        record["execution_status"] = "summary_not_ok"
        return record
    try:
        refs, written = output_graded_values(task, out_path)
    except Exception as exc:  # noqa: BLE001 — unreadable output is an execution failure
        record["execution_status"] = "output_read_error"
        record["output_read_error"] = f"{type(exc).__name__}: {exc}"[:300]
        return record

    ok, reason = sanity_check(refs, written)
    record["sanity_pass"] = ok
    record["sanity_reason"] = reason
    ok, reason = postcheck_soffice(task, out_path)
    record["postcheck_pass"] = ok
    record["postcheck_reason"] = reason
    record["execution_status"] = "output_written"
    record["output"] = f"outputs/{task['id']}.xlsx"
    record["graded_cells"] = len(refs)
    record["written_graded_cells"] = sum(value is not None for value in written.values())
    return record


async def generate_arm(tasks: list[dict], prompts: dict[str, dict], arm: dict, args, client) -> None:
    arm_dir = Path(args.out_dir) / arm["key"]
    (arm_dir / "outputs").mkdir(parents=True, exist_ok=True)
    responses_path = arm_dir / "responses.jsonl"
    generation_path = arm_dir / GENERATION_RECORDS_FILENAME
    existing = shared.read_jsonl(responses_path)
    done = {row["id"] for row in existing if row.get("status") == "completed"}
    generation_rows = shared.read_jsonl(generation_path)
    reusable = reusable_generation_records(generation_rows, done, prompts, arm, args)
    remaining = [task for task in tasks if task["id"] not in done]
    if not remaining:
        print(f"{arm['key']}: all {len(tasks)} responses already present")
        return

    api_sem = asyncio.Semaphore(args.concurrency)
    exec_sem = asyncio.Semaphore(args.execution_concurrency)
    write_lock = asyncio.Lock()
    completed = 0

    async def one(task: dict) -> None:
        nonlocal completed
        async with api_sem:
            prompt_row = prompts[task["id"]]
            generated = reusable.get(task["id"])
            if generated is None:
                response, latency_ms = await shared.complete_with_retries(
                    client,
                    model=arm["model"],
                    system=prompt_row["system"],
                    prompt=prompt_row["prompt"],
                    args=args,
                )
                record = shared.response_record(response, task, arm, latency_ms)
                record.update(
                    {
                        "prompt_sha256": prompt_row["sha256"],
                        "input_contract": CODEGEN_INPUT_CONTRACT,
                        "output_contract": CODEGEN_OUTPUT_CONTRACT,
                        "temperature": args.temperature,
                        "max_completion_tokens": args.max_completion_tokens,
                        "reasoning_effort": args.reasoning_effort,
                        "service_tier": args.service_tier,
                    }
                )
                async with write_lock:
                    shared.append_jsonl(generation_path, record)
                record["generation_reused"] = False
            else:
                record = dict(generated)
                record["generation_reused"] = True
            async with exec_sem:
                record = await asyncio.to_thread(
                    process_response_record,
                    record,
                    task,
                    arm_dir,
                    max_script_chars=args.max_script_chars,
                )
            async with write_lock:
                shared.append_jsonl(responses_path, record)
                completed += 1
                usage = record.get("usage") or {}
                print(
                    f"{arm['key']} {task['id']} {completed + len(done)}/{len(tasks)} "
                    f"{record['execution_status']} finish={record.get('finish_reason')} "
                    f"out_tokens={usage.get('completion_tokens')}",
                    flush=True,
                )

    async with asyncio.TaskGroup() as tg:
        for task in remaining:
            tg.create_task(one(task))


def write_predictions(tasks: list[dict], records: list[dict], arm_dir: Path) -> list[dict]:
    by_id = {record["id"]: record for record in records}
    rows = []
    for task in tasks:
        record = by_id.get(task["id"])
        row = {"id": task["id"]}
        if record is None:
            row["status"] = "missing_response"
        else:
            row["status"] = record.get("execution_status", "unknown")
            if record.get("execution_status") == "output_written" and record.get("output"):
                row["output"] = record["output"]
            if record.get("cost_usd") is not None:
                row["cost_usd"] = record["cost_usd"]
        rows.append(row)
    path = arm_dir / "predictions.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return rows


def generation_summary(tasks: list[dict], records: list[dict]) -> dict:
    by_id = {record["id"]: record for record in records}
    rows = [by_id.get(task["id"]) for task in tasks]
    present = [row for row in rows if row is not None]
    def count(predicate) -> int:
        return sum(1 for row in present if predicate(row))
    input_tokens = sum((row.get("usage") or {}).get("prompt_tokens") or 0 for row in present)
    output_tokens = sum((row.get("usage") or {}).get("completion_tokens") or 0 for row in present)
    cached_tokens = sum(shared.cached_prompt_tokens(row.get("usage") or {}) for row in present)
    costs = [row.get("cost_usd") for row in present if row.get("cost_usd") is not None]
    latencies = [row.get("latency_ms") for row in present if isinstance(row.get("latency_ms"), int)]
    execution_durations = [
        row.get("execution_duration_ms")
        for row in present
        if isinstance(row.get("execution_duration_ms"), int)
    ]
    rejection_counts = {}
    execution_counts = {}
    for row in present:
        if row.get("script_static_error"):
            key = row["script_static_error"]
            rejection_counts[key] = rejection_counts.get(key, 0) + 1
        status = row.get("execution_status")
        if status:
            execution_counts[status] = execution_counts.get(status, 0) + 1
    reasoning_tokens = sum(
        (((row.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
        for row in present
    )
    return {
        "responses": len(present),
        "missing_responses": len(tasks) - len(present),
        "script_static_valid": count(lambda row: row.get("script_static_valid")),
        "contract_exact": count(lambda row: row.get("contract_exact")),
        "rejection_reasons": rejection_counts,
        "execution_statuses": execution_counts,
        "output_written": count(lambda row: row.get("execution_status") == "output_written"),
        "sanity_pass": count(lambda row: row.get("sanity_pass") is True),
        "postcheck_pass": count(lambda row: row.get("postcheck_pass") is True),
        "finish_length": count(lambda row: row.get("finish_reason") == "length"),
        "input_tokens": input_tokens,
        "cached_input_tokens": cached_tokens,
        "output_tokens": output_tokens,
        "reasoning_tokens": reasoning_tokens,
        "visible_output_tokens": output_tokens - reasoning_tokens,
        "reasoning_chars": sum(row.get("reasoning_chars") or 0 for row in present),
        "script_chars": sum(row.get("script_chars") or 0 for row in present),
        "cost_usd": sum(costs) if len(costs) == len(present) else None,
        "mean_latency_s": round(sum(latencies) / len(latencies) / 1000, 3) if latencies else None,
        "generation_reused": count(lambda row: row.get("generation_reused") is True),
        "mean_execution_duration_s": (
            round(sum(execution_durations) / len(execution_durations) / 1000, 3)
            if execution_durations
            else None
        ),
        "total_execution_duration_s": (
            round(sum(execution_durations) / 1000, 3) if execution_durations else None
        ),
    }


def exact_sign_test_p(count_a: int, count_b: int) -> float | None:
    """Two-sided exact sign-test/McNemar p-value for paired discordance."""
    n = count_a + count_b
    if n == 0:
        return None
    k = min(count_a, count_b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2**n)
    return min(1.0, 2 * tail)


def score_all(tasks: list[dict], arms: list[dict], out_dir) -> dict:
    out_dir = Path(out_dir)
    result = {"arms": {}, "comparison": {}}
    items_by_arm = {}
    records_by_arm = {}
    for arm in arms:
        arm_dir = out_dir / arm["key"]
        records = shared.read_jsonl(arm_dir / "responses.jsonl")
        predictions = write_predictions(tasks, records, arm_dir)
        benchmark, items = score(
            predictions,
            tasks,
            recalc=False,
            oracle=False,
            predictions_path=arm_dir / "predictions.jsonl",
        )
        generation = generation_summary(tasks, records)
        arm_summary = {
            "model": arm["model"],
            "benchmark": benchmark,
            "generation": generation,
        }
        (arm_dir / "summary.json").write_text(json.dumps(arm_summary, indent=2, default=str))
        (arm_dir / "scored_items.json").write_text(
            json.dumps({"summary": benchmark, "items": items}, indent=2, default=str)
        )
        result["arms"][arm["key"]] = arm_summary
        items_by_arm[arm["key"]] = {item["id"]: item for item in items}
        records_by_arm[arm["key"]] = {record["id"]: record for record in records}

    if "base" in items_by_arm and "tuned" in items_by_arm:
        paired = {"both_pass": 0, "base_only": 0, "tuned_only": 0, "neither": 0, "incomplete": 0}
        strict_paired = {"both_pass": 0, "base_only": 0, "tuned_only": 0, "neither": 0}
        completion_paired = {"both_output": 0, "base_only": 0, "tuned_only": 0, "neither": 0}
        per_task = []
        both_graded_rows = []
        for task in tasks:
            base = items_by_arm["base"].get(task["id"], {})
            tuned = items_by_arm["tuned"].get(task["id"], {})
            base_record = records_by_arm["base"].get(task["id"], {})
            tuned_record = records_by_arm["tuned"].get(task["id"], {})
            base_pass = base.get("status") == "graded" and bool(base.get("pass"))
            tuned_pass = tuned.get("status") == "graded" and bool(tuned.get("pass"))
            base_output = base_record.get("execution_status") == "output_written"
            tuned_output = tuned_record.get("execution_status") == "output_written"

            if base.get("status") != "graded" or tuned.get("status") != "graded":
                paired["incomplete"] += 1
                category = "incomplete"
            elif base_pass and tuned_pass:
                paired["both_pass"] += 1
                category = "both_pass"
            elif base_pass:
                paired["base_only"] += 1
                category = "base_only"
            elif tuned_pass:
                paired["tuned_only"] += 1
                category = "tuned_only"
            else:
                paired["neither"] += 1
                category = "neither"

            if base_pass and tuned_pass:
                strict_category = "both_pass"
            elif base_pass:
                strict_category = "base_only"
            elif tuned_pass:
                strict_category = "tuned_only"
            else:
                strict_category = "neither"
            strict_paired[strict_category] += 1

            if base_output and tuned_output:
                completion_paired["both_output"] += 1
            elif base_output:
                completion_paired["base_only"] += 1
            elif tuned_output:
                completion_paired["tuned_only"] += 1
            else:
                completion_paired["neither"] += 1

            row = {
                "id": task["id"],
                "type": task["instruction_type"],
                "category": category,
                "strict_category": strict_category,
                "base_pass": base_pass,
                "tuned_pass": tuned_pass,
                "base_output_written": base_output,
                "tuned_output_written": tuned_output,
                "base_execution_status": base_record.get("execution_status"),
                "tuned_execution_status": tuned_record.get("execution_status"),
                "base_correct": base.get("correct"),
                "base_cells": base.get("cells"),
                "tuned_correct": tuned.get("correct"),
                "tuned_cells": tuned.get("cells"),
            }
            per_task.append(row)
            if base.get("status") == "graded" and tuned.get("status") == "graded":
                both_graded_rows.append(row)

        def micro(rows: list[dict], prefix: str) -> float | None:
            correct = sum(row.get(f"{prefix}_correct") or 0 for row in rows)
            cells = sum(row.get(f"{prefix}_cells") or 0 for row in rows)
            return round(correct / cells, 4) if cells else None

        base_summary = result["arms"]["base"]["benchmark"]
        tuned_summary = result["arms"]["tuned"]["benchmark"]
        result["comparison"] = {
            "paired": paired,
            "paired_meaning": "conditional on both arms producing scorer-readable outputs; incomplete means at least one output was missing",
            "paired_strict_missing_as_failure": strict_paired,
            "paired_strict_mcnemar_p": exact_sign_test_p(
                strict_paired["base_only"], strict_paired["tuned_only"]
            ),
            "output_completion_paired": completion_paired,
            "output_completion_mcnemar_p": exact_sign_test_p(
                completion_paired["base_only"], completion_paired["tuned_only"]
            ),
            "both_graded_count": len(both_graded_rows),
            "both_graded_micro_cell_accuracy": {
                "base": micro(both_graded_rows, "base"),
                "tuned": micro(both_graded_rows, "tuned"),
            },
            "pass_rate_delta_tuned_minus_base": (
                tuned_summary.get("pass_rate") - base_summary.get("pass_rate")
                if tuned_summary.get("pass_rate") is not None and base_summary.get("pass_rate") is not None
                else None
            ),
            "cell_accuracy_delta_tuned_minus_base": (
                tuned_summary.get("cell_accuracy") - base_summary.get("cell_accuracy")
                if tuned_summary.get("cell_accuracy") is not None and base_summary.get("cell_accuracy") is not None
                else None
            ),
            "per_task": per_task,
        }
    comparison_path = out_dir / "comparison.json"
    comparison_path.write_text(json.dumps(result, indent=2, default=str))
    return result


async def execute_plan(tasks: list[dict], prompts: dict[str, dict], arms: list[dict], plan: dict, args) -> dict:
    if not plan["within_cost_ceiling"]:
        raise RuntimeError(
            "conservative cost upper bound exceeds the ceiling; lower max completion tokens "
            "or explicitly raise --cost-ceiling"
        )
    shared._load_env()
    if not os.environ.get("FIREWORKS_API_KEY"):
        raise RuntimeError("FIREWORKS_API_KEY is not set in the environment or .env")
    shared.write_eval_config(plan, args)
    client = openai.AsyncOpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=FIREWORKS_BASE_URL,
        timeout=300.0,
        max_retries=0,
    )
    try:
        for arm in arms:
            print(f"starting arm {arm['key']}: {arm['model']}", flush=True)
            await generate_arm(tasks, prompts, arm, args, client)
    finally:
        await client.close()
    return score_all(tasks, arms, args.out_dir)


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", default=str(sb_split.DEFAULT_DATASET))
    parser.add_argument("--split", default=str(sb_split.DEFAULT_SPLIT))
    parser.add_argument("--part", choices=("holdout", "train"), default="holdout")
    parser.add_argument("--ids", default="", help="comma-separated ids within the selected frozen part/rule")
    parser.add_argument("--target-rule", default="sheet-or-large", choices=("sheet-or-large", "sheet", "large-cell", "all"))
    parser.add_argument("--large-cell-threshold", type=int, default=100)
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--base-model", default=DEFAULT_BASE_MODEL)
    parser.add_argument("--tuned-model", default=DEFAULT_TUNED_MODEL)
    parser.add_argument("--arms", default="base,tuned")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-completion-tokens", type=int, default=12000)
    parser.add_argument("--reasoning-effort", default="max", choices=("low", "high", "max"))
    parser.add_argument("--service-tier", default="default", choices=("auto", "default", "flex", "priority", "spot"))
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--execution-concurrency", type=int, default=2)
    parser.add_argument("--max-script-chars", type=int, default=DEFAULT_MAX_SCRIPT_CHARS)
    parser.add_argument("--cost-ceiling", type=float, default=0.75)
    parser.add_argument("--cost-contingency", type=float, default=0.20)
    parser.add_argument("--approval-quote", default="")
    parser.add_argument("--execute", action="store_true", help="make billed Fireworks inference requests")
    parser.add_argument("--score-only", action="store_true", help="rescore existing local responses without inference")
    args = parser.parse_args(argv)
    if args.max_completion_tokens < 1:
        parser.error("--max-completion-tokens must be positive")
    if args.concurrency < 1 or args.execution_concurrency < 1:
        parser.error("--concurrency and --execution-concurrency must be positive")
    if args.cost_contingency < 0:
        parser.error("--cost-contingency must be nonnegative")
    if args.large_cell_threshold < 0:
        parser.error("--large-cell-threshold must be nonnegative")
    return args


def print_score_summary(result: dict) -> None:
    for key, arm in result.get("arms", {}).items():
        bench = arm["benchmark"]
        gen = arm["generation"]
        print(
            f"{key}: pass_rate={bench.get('pass_rate')} "
            f"cell_accuracy={bench.get('cell_accuracy')} "
            f"cell_level={bench.get('pass_rate_cell_level')} "
            f"sheet_level={bench.get('pass_rate_sheet_level')} "
            f"script_static_valid={gen.get('script_static_valid')} "
            f"output_written={gen.get('output_written')} "
            f"finish_length={gen.get('finish_length')} "
            f"cost={gen.get('cost_usd')}"
        )
    comparison = result.get("comparison") or {}
    if comparison:
        print(f"paired: {comparison.get('paired')}")
        print(f"pass_rate delta tuned-base: {comparison.get('pass_rate_delta_tuned_minus_base')}")
        print(f"cell_accuracy delta tuned-base: {comparison.get('cell_accuracy_delta_tuned_minus_base')}")


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        arms = arm_specs(args)
        tasks, split, selection = select_tasks(
            args.split,
            args.dataset_dir,
            part=args.part,
            ids=args.ids or None,
            target_rule=args.target_rule,
            large_cell_threshold=args.large_cell_threshold,
        )
        if args.score_only:
            result = score_all(tasks, arms, args.out_dir)
            print_score_summary(result)
            return 0

        prompts = render_prompts(tasks)
        plan = build_plan(tasks, prompts, arms, split, selection, args)
        print_plan(plan)
        if not args.execute:
            print("  pass --execute only after explicit approval of this exact plan")
            return 0
        if not args.approval_quote:
            raise ValueError("--approval-quote is required with --execute")
        result = asyncio.run(execute_plan(tasks, prompts, arms, plan, args))
        print_score_summary(result)
        return 0
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
