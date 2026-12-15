"""Paired direct-values holdout evaluation for Fireworks GLM/LoRA models.

Dry-run by default. `--execute` is required before any inference request. The
full evaluation uses only frozen holdout task inputs and writes all responses,
predictions, scores, and cost accounting under a gitignored output directory.
This is a one-shot mechanism evaluation of the values-SFT contract: no repair
loop, no codegen fallback, no response-format constraint, and no use of holdout
goldens until local scoring after generation is complete.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
HARNESS = REPO / "harness"
for path in (str(ROOT), str(HARNESS)):
    if path not in sys.path:
        sys.path.insert(0, path)

import openai

import sb_split
from build_sft_clean import (
    INPUT_CONTRACT,
    canonical_completion,
    canonical_training_input,
    graded_cell_coverage,
)
from evaluate import score
from parsing import parse_answer
from pipeline import write_output
from sb import load_dataset

DEFAULT_BASE_MODEL = "accounts/fireworks/models/glm-5p3-flash"
DEFAULT_TUNED_MODEL = "accounts/papajams/models/tieout-sb-values-300100-20261215"
DEFAULT_OUT_DIR = ROOT / "data" / "eval" / "fireworks_values_holdout_v1"
FIREWORKS_BASE_URL = "https://api.fireworks.ai/inference/v1"

# Standard serverless rates for GLM 5.3 Flash, fetched from Fireworks pricing
# during the 2026-12-15 planning pass. Cached input is accounted when usage
# reports it, but the preflight upper bound assumes no cache hits.
INPUT_USD_PER_MTOK = 0.15
CACHED_INPUT_USD_PER_MTOK = 0.03
OUTPUT_USD_PER_MTOK = 0.50

RETRYABLE_STATUSES = {404, 408, 409, 429}
RETRY_DELAYS_S = (5.0, 15.0, 30.0)


def _load_env() -> None:
    for env_path in (REPO / ".env", ROOT / ".env"):
        if not env_path.exists():
            continue
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def append_jsonl(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        f.flush()
        os.fsync(f.fileno())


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
) -> tuple[list[dict], dict]:
    if part not in ("train", "holdout"):
        raise ValueError("part must be train or holdout")
    split = sb_split.load_verified_split(split_path, dataset_dir)
    split_ids = [str(tid) for tid in split[f"{part}_ids"]]
    allowed = set(split_ids)
    if ids:
        selected = [tid.strip() for tid in ids.split(",") if tid.strip()]
        outside = sorted(set(selected) - allowed)
        if outside:
            raise ValueError(f"ids outside the frozen {part} part: {','.join(outside)}")
    else:
        selected = split_ids
    tasks_by_id = {str(task["id"]): task for task in load_dataset(dataset_dir)}
    missing = [tid for tid in selected if tid not in tasks_by_id]
    if missing:
        raise ValueError(f"frozen split ids missing from dataset: {','.join(missing[:8])}")
    return [tasks_by_id[tid] for tid in selected], split


def render_prompts(tasks: list[dict]) -> dict[str, dict]:
    rendered = {}
    for task in tasks:
        system, prompt = canonical_training_input(task)
        rendered[task["id"]] = {
            "system": system,
            "prompt": prompt,
            "chars": len(system) + len(prompt),
            "sha256": sha256_text(system + "\n" + prompt),
        }
    return rendered


def prompts_fingerprint(tasks: list[dict], prompts: dict[str, dict]) -> str:
    payload = "".join(
        f"{task['id']}\0{prompts[task['id']]['sha256']}\n" for task in tasks
    )
    return sha256_text(payload)


def estimate_upper_bound(
    tasks: list[dict],
    prompts: dict[str, dict],
    arms: list[dict],
    *,
    max_completion_tokens: int,
    contingency: float,
) -> dict:
    """Conservative standard-rate bound using characters as a token proxy.

    Workbook prompts are mostly ASCII. Treating every character as one token is
    intentionally conservative relative to the observed tokenizer count, while
    the output side is a hard API cap. The contingency covers chat-template
    overhead and rare transport ambiguity; it is not a billing guarantee.
    """
    input_upper_tokens = sum(prompts[task["id"]]["chars"] for task in tasks) * len(arms)
    output_upper_tokens = max_completion_tokens * len(tasks) * len(arms)
    input_cost = input_upper_tokens * INPUT_USD_PER_MTOK / 1_000_000
    output_cost = output_upper_tokens * OUTPUT_USD_PER_MTOK / 1_000_000
    subtotal = input_cost + output_cost
    return {
        "input_upper_tokens": input_upper_tokens,
        "output_upper_tokens": output_upper_tokens,
        "input_upper_cost_usd": input_cost,
        "output_upper_cost_usd": output_cost,
        "upper_cost_usd": subtotal,
        "contingency_fraction": contingency,
        "upper_cost_with_contingency_usd": subtotal * (1.0 + contingency),
    }


def build_plan(tasks, prompts, arms, split, args) -> dict:
    estimate = estimate_upper_bound(
        tasks,
        prompts,
        arms,
        max_completion_tokens=args.max_completion_tokens,
        contingency=args.cost_contingency,
    )
    return {
        "account": "papajams (resolved through FIREWORKS_API_KEY at execution)",
        "surface": "serverless chat completions; tuned adapter through SMI",
        "input_contract": INPUT_CONTRACT,
        "part": args.part,
        "task_count": len(tasks),
        "task_ids_sha256": sha256_text("\n".join(task["id"] for task in tasks)),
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
    print("Fireworks paired values evaluation plan (dry run; no network calls):")
    print(f"  surface: {plan['surface']}")
    print(f"  part/tasks: {plan['part']} / {plan['task_count']}")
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
    print(f"  concurrency: {plan['concurrency']}")
    print(
        "  conservative standard-rate upper bound: "
        f"${est['upper_cost_usd']:.3f} "
        f"(input<={est['input_upper_tokens']}, output<={est['output_upper_tokens']}); "
        f"with {est['contingency_fraction']:.0%} contingency "
        f"${est['upper_cost_with_contingency_usd']:.3f}"
    )
    print(f"  cost ceiling: ${plan['cost_ceiling_usd']:.2f}; within ceiling: {plan['within_cost_ceiling']}")


def usage_as_dict(usage) -> dict:
    if usage is None:
        return {}
    if isinstance(usage, dict):
        return dict(usage)
    if hasattr(usage, "model_dump"):
        return usage.model_dump()
    return {
        key: getattr(usage, key)
        for key in ("prompt_tokens", "completion_tokens", "total_tokens")
        if getattr(usage, key, None) is not None
    }


def cached_prompt_tokens(usage: dict) -> int:
    details = usage.get("prompt_tokens_details") or {}
    for value in (
        usage.get("prompt_cache_hit_tokens"),
        usage.get("cached_tokens"),
        details.get("cached_tokens") if isinstance(details, dict) else None,
    ):
        if isinstance(value, int):
            return value
    return 0


def usage_cost_usd(usage: dict) -> float | None:
    prompt = usage.get("prompt_tokens")
    completion = usage.get("completion_tokens")
    if not isinstance(prompt, int) or not isinstance(completion, int):
        return None
    cached = min(cached_prompt_tokens(usage), prompt)
    uncached = prompt - cached
    return (
        uncached * INPUT_USD_PER_MTOK
        + cached * CACHED_INPUT_USD_PER_MTOK
        + completion * OUTPUT_USD_PER_MTOK
    ) / 1_000_000


def message_text(message) -> str:
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                parts.append(str(part.get("text") or ""))
            elif hasattr(part, "text"):
                parts.append(str(part.text))
        return "".join(parts)
    return ""


def response_record(response, task: dict, arm: dict, latency_ms: int) -> dict:
    choice = response.choices[0]
    message = choice.message
    content = message_text(message)
    reasoning = getattr(message, "reasoning_content", None) or ""
    usage = usage_as_dict(getattr(response, "usage", None))
    return {
        "id": task["id"],
        "arm": arm["key"],
        "model": arm["model"],
        "status": "completed",
        "latency_ms": latency_ms,
        "finish_reason": getattr(choice, "finish_reason", None),
        "content": content,
        "content_sha256": sha256_text(content),
        "reasoning_chars": len(reasoning),
        "reasoning_sha256": sha256_text(reasoning) if reasoning else None,
        "usage": usage,
        "cost_usd": usage_cost_usd(usage),
    }


def process_response_record(record: dict, task: dict, arm_dir: Path) -> dict:
    """Parse and materialize a completed response; mutate and return the record."""
    content = record.get("content") or ""
    canonical, canonical_error = canonical_completion(content, max_chars=1_000_000_000)
    record["canonical_schema_valid"] = canonical_error is None
    record["canonical_error"] = canonical_error
    record["canonical_exact"] = canonical_error is None and canonical == content.strip()
    if canonical_error is None:
        missing, extra = graded_cell_coverage(task, canonical)
        record["coverage_missing_cells"] = len(missing)
        record["coverage_extra_cells"] = len(extra)
        record["exact_graded_coverage"] = not missing and not extra
    try:
        answer = parse_answer(content)
    except Exception as exc:  # noqa: BLE001 — parser failure is a scored outcome
        record["parse_status"] = "parse_error"
        record["parse_error"] = f"{type(exc).__name__}: {exc}"[:300]
        return record
    out_path = arm_dir / "outputs" / f"{task['id']}.xlsx"
    try:
        info = write_output(task, answer, out_path)
    except Exception as exc:  # noqa: BLE001 — writer failure is a scored outcome
        record["parse_status"] = "write_error"
        record["parse_error"] = f"{type(exc).__name__}: {exc}"[:300]
        return record
    record["parse_status"] = "ok"
    record["output"] = f"outputs/{task['id']}.xlsx"
    record["output_cells"] = len(answer.cells)
    record["written_cells"] = len(info.get("written") or {})
    record["graded_cells"] = len(info.get("graded") or [])
    if "coverage_missing_cells" not in record:
        record["coverage_missing_cells"] = max(record["graded_cells"] - record["written_cells"], 0)
        record["coverage_extra_cells"] = None
        record["exact_graded_coverage"] = record["coverage_missing_cells"] == 0
    return record


def retryable_error(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    if status in RETRYABLE_STATUSES or (isinstance(status, int) and status >= 500):
        return True
    return isinstance(exc, (openai.APIConnectionError, openai.APITimeoutError, asyncio.TimeoutError))


async def complete_with_retries(client, *, model: str, system: str, prompt: str, args) -> tuple[object, int]:
    attempts = len(RETRY_DELAYS_S) + 1
    for attempt in range(attempts):
        started = time.time()
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                temperature=args.temperature,
                max_completion_tokens=args.max_completion_tokens,
                extra_body={
                    "reasoning_effort": args.reasoning_effort,
                    "service_tier": args.service_tier,
                },
            )
            return response, int((time.time() - started) * 1000)
        except Exception as exc:  # noqa: BLE001 — classify transport/API failures uniformly
            if attempt == attempts - 1 or not retryable_error(exc):
                raise
            await asyncio.sleep(RETRY_DELAYS_S[attempt])
    raise RuntimeError("unreachable retry state")


async def generate_arm(tasks: list[dict], prompts: dict[str, dict], arm: dict, args, client) -> None:
    arm_dir = Path(args.out_dir) / arm["key"]
    (arm_dir / "outputs").mkdir(parents=True, exist_ok=True)
    responses_path = arm_dir / "responses.jsonl"
    existing = read_jsonl(responses_path)
    done = {row["id"] for row in existing if row.get("status") == "completed"}
    remaining = [task for task in tasks if task["id"] not in done]
    if not remaining:
        print(f"{arm['key']}: all {len(tasks)} responses already present")
        return

    sem = asyncio.Semaphore(args.concurrency)
    write_lock = asyncio.Lock()
    completed = 0

    async def one(task: dict) -> None:
        nonlocal completed
        async with sem:
            prompt_row = prompts[task["id"]]
            response, latency_ms = await complete_with_retries(
                client,
                model=arm["model"],
                system=prompt_row["system"],
                prompt=prompt_row["prompt"],
                args=args,
            )
            record = response_record(response, task, arm, latency_ms)
            record.update(
                {
                    "prompt_sha256": prompt_row["sha256"],
                    "input_contract": INPUT_CONTRACT,
                    "temperature": args.temperature,
                    "max_completion_tokens": args.max_completion_tokens,
                    "reasoning_effort": args.reasoning_effort,
                    "service_tier": args.service_tier,
                }
            )
            record = await asyncio.to_thread(process_response_record, record, task, arm_dir)
            async with write_lock:
                append_jsonl(responses_path, record)
                completed += 1
                usage = record.get("usage") or {}
                print(
                    f"{arm['key']} {task['id']} {completed + len(done)}/{len(tasks)} "
                    f"{record['parse_status']} finish={record.get('finish_reason')} "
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
            row["status"] = record.get("parse_status", "unknown")
            if record.get("output"):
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
    cached_tokens = sum(cached_prompt_tokens(row.get("usage") or {}) for row in present)
    costs = [row.get("cost_usd") for row in present if row.get("cost_usd") is not None]
    latencies = [row.get("latency_ms") for row in present if isinstance(row.get("latency_ms"), int)]
    return {
        "responses": len(present),
        "missing_responses": len(tasks) - len(present),
        "parse_ok": count(lambda row: row.get("parse_status") == "ok"),
        "parse_errors": count(lambda row: row.get("parse_status") == "parse_error"),
        "write_errors": count(lambda row: row.get("parse_status") == "write_error"),
        "canonical_schema_valid": count(lambda row: row.get("canonical_schema_valid")),
        "canonical_exact": count(lambda row: row.get("canonical_exact")),
        "exact_graded_coverage": count(lambda row: row.get("exact_graded_coverage")),
        "finish_length": count(lambda row: row.get("finish_reason") == "length"),
        "coverage_missing_cells": sum(row.get("coverage_missing_cells") or 0 for row in present),
        "coverage_extra_cells": sum(row.get("coverage_extra_cells") or 0 for row in present),
        "input_tokens": input_tokens,
        "cached_input_tokens": cached_tokens,
        "output_tokens": output_tokens,
        "reasoning_chars": sum(row.get("reasoning_chars") or 0 for row in present),
        "cost_usd": sum(costs) if len(costs) == len(present) else None,
        "mean_latency_s": round(sum(latencies) / len(latencies) / 1000, 3) if latencies else None,
    }


def score_all(tasks: list[dict], arms: list[dict], out_dir) -> dict:
    out_dir = Path(out_dir)
    result = {"arms": {}, "comparison": {}}
    items_by_arm = {}
    for arm in arms:
        arm_dir = out_dir / arm["key"]
        records = read_jsonl(arm_dir / "responses.jsonl")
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

    if "base" in items_by_arm and "tuned" in items_by_arm:
        paired = {"both_pass": 0, "base_only": 0, "tuned_only": 0, "neither": 0, "incomplete": 0}
        per_task = []
        for task in tasks:
            base = items_by_arm["base"].get(task["id"], {})
            tuned = items_by_arm["tuned"].get(task["id"], {})
            if base.get("status") != "graded" or tuned.get("status") != "graded":
                paired["incomplete"] += 1
                category = "incomplete"
            elif base.get("pass") and tuned.get("pass"):
                paired["both_pass"] += 1
                category = "both_pass"
            elif base.get("pass"):
                paired["base_only"] += 1
                category = "base_only"
            elif tuned.get("pass"):
                paired["tuned_only"] += 1
                category = "tuned_only"
            else:
                paired["neither"] += 1
                category = "neither"
            per_task.append({
                "id": task["id"],
                "type": task["instruction_type"],
                "category": category,
                "base_correct": base.get("correct"),
                "base_cells": base.get("cells"),
                "tuned_correct": tuned.get("correct"),
                "tuned_cells": tuned.get("cells"),
            })
        base_summary = result["arms"]["base"]["benchmark"]
        tuned_summary = result["arms"]["tuned"]["benchmark"]
        result["comparison"] = {
            "paired": paired,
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


def write_eval_config(plan: dict, args) -> None:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = dict(plan)
    payload["approval_quote"] = args.approval_quote
    payload["out_dir"] = str(out_dir)
    (out_dir / "eval_config.json").write_text(json.dumps(payload, indent=2, default=str))


async def execute_plan(tasks: list[dict], prompts: dict[str, dict], arms: list[dict], plan: dict, args) -> dict:
    if not plan["within_cost_ceiling"]:
        raise RuntimeError(
            "conservative cost upper bound exceeds the ceiling; lower max completion tokens "
            "or explicitly raise --cost-ceiling"
        )
    _load_env()
    if not os.environ.get("FIREWORKS_API_KEY"):
        raise RuntimeError("FIREWORKS_API_KEY is not set in the environment or .env")
    write_eval_config(plan, args)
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
    parser.add_argument("--ids", default="", help="comma-separated ids within the selected frozen part")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--base-model", default=DEFAULT_BASE_MODEL)
    parser.add_argument("--tuned-model", default=DEFAULT_TUNED_MODEL)
    parser.add_argument("--arms", default="base,tuned")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-completion-tokens", type=int, default=6000)
    parser.add_argument("--reasoning-effort", default="max", choices=("low", "medium", "high", "max"))
    parser.add_argument("--service-tier", default="default", choices=("auto", "default", "flex", "priority", "spot"))
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--cost-ceiling", type=float, default=1.0)
    parser.add_argument("--cost-contingency", type=float, default=0.20)
    parser.add_argument("--approval-quote", default="")
    parser.add_argument("--execute", action="store_true", help="make billed Fireworks inference requests")
    parser.add_argument("--score-only", action="store_true", help="rescore existing local responses without inference")
    args = parser.parse_args(argv)
    if args.max_completion_tokens < 1:
        parser.error("--max-completion-tokens must be positive")
    if args.concurrency < 1:
        parser.error("--concurrency must be positive")
    if args.cost_contingency < 0:
        parser.error("--cost-contingency must be nonnegative")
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
            f"parse_errors={gen.get('parse_errors')} "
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
        tasks, split = select_tasks(
            args.split,
            args.dataset_dir,
            part=args.part,
            ids=args.ids or None,
        )
        if args.score_only:
            result = score_all(tasks, arms, args.out_dir)
            print_score_summary(result)
            return 0

        prompts = render_prompts(tasks)
        plan = build_plan(tasks, prompts, arms, split, args)
        print_plan(plan)
        if not args.execute:
            print("  pass --execute only after explicit approval of this exact plan")
            return 0
        result = asyncio.run(execute_plan(tasks, prompts, arms, plan, args))
        print_score_summary(result)
        return 0
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
