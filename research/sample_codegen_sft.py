"""Dry-run-first train-only codegen rejection sampler for Fireworks.

Samples frozen train tasks with the canonical codegen contract, executes each
candidate script in the local sandbox, and keeps only scripts whose output
exactly matches the train task's golden workbook. `--execute` is required before
any inference request. The default target group is the set of train tasks not
covered by the direct-values SFT arm; holdout IDs are refused before sampling.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
for path in (str(ROOT),):
    if path not in sys.path:
        sys.path.insert(0, path)

import openai

import codegen_sft
import sb_split
from evaluate_fireworks_values import (
    CACHED_INPUT_USD_PER_MTOK,
    INPUT_USD_PER_MTOK,
    OUTPUT_USD_PER_MTOK,
    cached_prompt_tokens,
    complete_with_retries,
    message_text,
    usage_as_dict,
)

DEFAULT_MODEL = "accounts/fireworks/models/glm-5p3-flash"
DEFAULT_OUT_DIR = ROOT / "data" / "sft" / "codegen_values_excluded_v1"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_env() -> None:
    for env_path in (REPO / ".env", ROOT / ".env"):
        if not env_path.exists():
            continue
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        f.flush()
        os.fsync(f.fileno())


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


def render_prompts(tasks: list[dict]) -> dict[str, dict]:
    rendered = {}
    for task in tasks:
        system, prompt = codegen_sft.canonical_codegen_input(task)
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
    *,
    samples_per_task: int,
    max_completion_tokens: int,
    contingency: float,
) -> dict:
    input_upper_tokens = sum(prompts[task["id"]]["chars"] for task in tasks) * samples_per_task
    output_upper_tokens = max_completion_tokens * len(tasks) * samples_per_task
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
        "upper_cost_with_contingency_usd": subtotal * (1 + contingency),
    }


def build_plan(tasks: list[dict], prompts: dict[str, dict], selection: dict, args) -> dict:
    estimate = estimate_upper_bound(
        tasks,
        prompts,
        samples_per_task=args.n,
        max_completion_tokens=args.max_completion_tokens,
        contingency=args.contingency,
    )
    return {
        "account": "papajams (resolved through FIREWORKS_API_KEY at execution)",
        "surface": "serverless chat completions for train-only rejection sampling",
        "input_contract": codegen_sft.CODEGEN_INPUT_CONTRACT,
        "output_contract": codegen_sft.CODEGEN_OUTPUT_CONTRACT,
        "target_group": selection["target_group"],
        "task_count": len(tasks),
        "task_ids_sha256": sha256_text("\n".join(task["id"] for task in tasks)),
        "split_hash": selection["split_hash"],
        "prompts_sha256": prompts_fingerprint(tasks, prompts),
        "model": args.model,
        "samples_per_task": args.n,
        "decoding": {
            "temperature": args.temperature,
            "max_completion_tokens": args.max_completion_tokens,
            "reasoning_effort": args.reasoning_effort,
            "service_tier": args.service_tier,
        },
        "concurrency": args.concurrency,
        "execution_concurrency": args.execution_concurrency,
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
    print("Fireworks train-only codegen sampling plan (dry run; no network calls):")
    print("  surface: serverless chat completions; accepted scripts verified against train goldens")
    print(f"  target group/tasks: {plan['target_group']} / {plan['task_count']}")
    print(f"  split hash: {plan['split_hash']}")
    print(f"  prompts hash: {plan['prompts_sha256']}")
    print(f"  model: {plan['model']}")
    decoding = plan["decoding"]
    print(
        "  decoding: "
        f"temperature={decoding['temperature']} "
        f"max_completion_tokens={decoding['max_completion_tokens']} "
        f"reasoning_effort={decoding['reasoning_effort']} "
        f"service_tier={decoding['service_tier']}"
    )
    print(
        f"  samples per task: {plan['samples_per_task']}; "
        f"API concurrency: {plan['concurrency']}; "
        f"execution concurrency: {plan['execution_concurrency']}"
    )
    print(
        "  conservative standard-rate upper bound: "
        f"${est['upper_cost_usd']:.3f} "
        f"(input<={est['input_upper_tokens']}, output<={est['output_upper_tokens']}); "
        f"with {est['contingency_fraction']:.0%} contingency "
        f"${est['upper_cost_with_contingency_usd']:.3f}"
    )
    print(f"  cost ceiling: ${plan['cost_ceiling_usd']:.2f}; within ceiling: {plan['within_cost_ceiling']}")
    print("  pass --execute only after explicit approval of this exact plan")


def safe_name(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text)


def sample_response_record(response, task: dict, sample_idx: int, latency_ms: int, args) -> dict:
    choice = response.choices[0]
    message = choice.message
    content = message_text(message)
    reasoning = getattr(message, "reasoning_content", None) or ""
    usage = usage_as_dict(getattr(response, "usage", None))
    return {
        "id": task["id"],
        "sample_idx": sample_idx,
        "model": args.model,
        "latency_ms": latency_ms,
        "finish_reason": getattr(choice, "finish_reason", None),
        "content": content,
        "content_sha256": sha256_text(content),
        "reasoning_chars": len(reasoning),
        "reasoning_sha256": sha256_text(reasoning) if reasoning else None,
        "usage": usage,
        "cost_usd": usage_cost_usd(usage),
    }, content


def trajectory_record(
    record: dict,
    task: dict,
    prompt_row: dict,
    canonical: str,
    code: str,
    execution_meta: dict | None,
    target_group: str,
) -> dict:
    trajectory = {
        "id": task["id"],
        "kind": "sheet-level" if "sheet" in (task.get("instruction_type") or "").lower() else "cell-level",
        "path": "codegen",
        "system": prompt_row["system"],
        "prompt": prompt_row["prompt"],
        "completion": canonical,
        "sample_idx": int(record.get("sample_idx") or 0),
        "latency_s": round((record.get("latency_ms") or 0) / 1000, 3),
        "in_tokens": (record.get("usage") or {}).get("prompt_tokens"),
        "out_tokens": (record.get("usage") or {}).get("completion_tokens"),
        "cost_usd": record.get("cost_usd"),
        "input_contract": codegen_sft.CODEGEN_INPUT_CONTRACT,
        "output_contract": codegen_sft.CODEGEN_OUTPUT_CONTRACT,
        "target_group": target_group,
        "script_sha256": sha256_text(code),
        "content_sha256": record["content_sha256"],
        "finish_reason": record.get("finish_reason"),
    }
    if execution_meta:
        trajectory.update(execution_meta)
    return trajectory


def write_jsonl_atomic(path: Path, rows: list[dict]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(row, ensure_ascii=False, default=str) + "\n" for row in rows))
    tmp.replace(path)


async def reverify_saved_contract_rows(
    tasks: list[dict],
    prompts: dict[str, dict],
    args,
    exec_sem: asyncio.Semaphore,
) -> dict:
    """Re-run the current contract/execution gates over saved raw candidates.

    This is local-only recovery for validator fixes: it never makes another API
    request and never retries a paid sample. Saved train-only raw content is the
    source of truth; accepted rows are appended to the trajectory file.
    """
    out_dir = Path(args.out_dir)
    samples_path = out_dir / "samples.jsonl"
    rows = read_jsonl(samples_path)
    if not rows:
        return {"rows": 0, "rechecked": 0, "accepted": 0}
    tasks_by_id = {task["id"]: task for task in tasks}
    trajectories_path = out_dir / "codegen_trajectories.jsonl"
    existing = {
        (row.get("id"), int(row.get("sample_idx") or 0), row.get("script_sha256"))
        for row in read_jsonl(trajectories_path)
        if row.get("id") is not None
    }
    rechecked = 0
    accepted_rows = []
    changed = False
    for row in rows:
        if row.get("status") != "rejected_contract" or not row.get("content"):
            continue
        tid = str(row.get("id") or "")
        task = tasks_by_id.get(tid)
        prompt_row = prompts.get(tid)
        if task is None or prompt_row is None:
            continue
        if row.get("prompt_sha256") != prompt_row["sha256"]:
            row["status"] = "rejected_contract"
            row["reason"] = "stale_prompt"
            changed = True
            continue
        rechecked += 1
        sample_idx = int(row.get("sample_idx") or 0)
        canonical, code, contract_error = codegen_sft.canonical_script_completion(
            row.get("content"), max_chars=args.max_script_chars
        )
        execution_meta = None
        if contract_error:
            status = "rejected_contract"
            reason = contract_error
        else:
            work_dir = out_dir / "tmp_outputs" / f"reverify-{safe_name(tid)}-{sample_idx}"
            async with exec_sem:
                execution_meta, verify_error = await asyncio.to_thread(
                    codegen_sft.execute_and_verify_script,
                    task,
                    code,
                    work_dir,
                )
            if verify_error:
                status = "rejected_verify"
                reason = verify_error
            else:
                status = "accepted"
                reason = None
        row["status"] = status
        row["reason"] = reason
        row["contract_reverified"] = True
        if execution_meta:
            row.update(execution_meta)
        changed = True
        if status == "accepted":
            trajectory = trajectory_record(
                row, task, prompt_row, canonical, code, execution_meta, args.target_group
            )
            key = (tid, sample_idx, trajectory["script_sha256"])
            if key not in existing:
                existing.add(key)
                accepted_rows.append(trajectory)
    if changed:
        write_jsonl_atomic(samples_path, rows)
    for trajectory in accepted_rows:
        append_jsonl(trajectories_path, trajectory)
    return {"rows": len(rows), "rechecked": rechecked, "accepted": len(accepted_rows)}


async def sample_one(
    task: dict,
    sample_idx: int,
    prompts: dict[str, dict],
    args,
    client,
    sem: asyncio.Semaphore,
    exec_sem: asyncio.Semaphore,
    write_lock: asyncio.Lock,
    state: dict,
) -> None:
    async with sem:
        prompt_row = prompts[task["id"]]
        response, latency_ms = await complete_with_retries(
            client,
            model=args.model,
            system=prompt_row["system"],
            prompt=prompt_row["prompt"],
            args=args,
        )
        record, content = sample_response_record(response, task, sample_idx, latency_ms, args)
        canonical, code, contract_error = codegen_sft.canonical_script_completion(
            content, max_chars=args.max_script_chars
        )
        execution_meta = None
        if contract_error:
            status = "rejected_contract"
            reason = contract_error
        else:
            work_dir = Path(args.out_dir) / "tmp_outputs" / f"{safe_name(task['id'])}-{sample_idx}"
            async with exec_sem:
                execution_meta, verify_error = await asyncio.to_thread(
                    codegen_sft.execute_and_verify_script,
                    task,
                    code,
                    work_dir,
                )
            if verify_error:
                status = "rejected_verify"
                reason = verify_error
            else:
                status = "accepted"
                reason = None

        record.update({
            "status": status,
            "reason": reason,
            "input_contract": codegen_sft.CODEGEN_INPUT_CONTRACT,
            "output_contract": codegen_sft.CODEGEN_OUTPUT_CONTRACT,
            "prompt_sha256": prompt_row["sha256"],
            "temperature": args.temperature,
            "max_completion_tokens": args.max_completion_tokens,
            "reasoning_effort": args.reasoning_effort,
            "service_tier": args.service_tier,
        })
        if execution_meta:
            record.update(execution_meta)
        async with write_lock:
            if status == "accepted":
                trajectory = trajectory_record(
                    record, task, prompt_row, canonical, code, execution_meta, args.target_group
                )
                append_jsonl(Path(args.out_dir) / "codegen_trajectories.jsonl", trajectory)
            append_jsonl(Path(args.out_dir) / "samples.jsonl", record)
            state["completed"] += 1
            state["statuses"][status] += 1
            print(
                f"{task['id']} sample {sample_idx} {state['completed']}/{state['total']} "
                f"{status} reason={reason} cost={record.get('cost_usd')}",
                flush=True,
            )


async def execute_sampling(tasks: list[dict], prompts: dict[str, dict], plan: dict, args) -> dict:
    if not plan["within_cost_ceiling"]:
        raise RuntimeError(
            "conservative cost upper bound exceeds the ceiling; reduce tasks/samples/cap "
            "or explicitly raise --cost-ceiling"
        )
    _load_env()
    if not os.environ.get("FIREWORKS_API_KEY"):
        raise RuntimeError("FIREWORKS_API_KEY is not set in the environment or .env")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "sampling_config.json").write_text(json.dumps({**plan, "approval_quote": args.approval_quote}, indent=2))

    samples_path = out_dir / "samples.jsonl"
    exec_sem = asyncio.Semaphore(args.execution_concurrency)
    reverify_summary = await reverify_saved_contract_rows(tasks, prompts, args, exec_sem)
    if reverify_summary.get("rechecked"):
        print("local re-verification of saved candidates: " + json.dumps(reverify_summary, sort_keys=True), flush=True)
    attempted = {
        (row.get("id"), int(row.get("sample_idx")))
        for row in read_jsonl(samples_path)
        if row.get("id") is not None and row.get("sample_idx") is not None
    }
    work = [
        (task, idx)
        for task in tasks
        for idx in range(args.n)
        if (task["id"], idx) not in attempted
    ]
    if not work:
        print("all requested samples already have attempt records")
    client = openai.AsyncOpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url="https://api.fireworks.ai/inference/v1",
        timeout=300.0,
        max_retries=0,
    )
    state = {"completed": 0, "total": len(work), "statuses": Counter()}
    sem = asyncio.Semaphore(args.concurrency)
    write_lock = asyncio.Lock()
    try:
        async with asyncio.TaskGroup() as tg:
            for task, idx in work:
                tg.create_task(sample_one(task, idx, prompts, args, client, sem, exec_sem, write_lock, state))
    finally:
        await client.close()

    samples = read_jsonl(samples_path)
    trajectories = read_jsonl(out_dir / "codegen_trajectories.jsonl")
    summary = {
        "reverified_saved_candidates": reverify_summary,
        "attempted_records": len(samples),
        "accepted_records": len(trajectories),
        "unique_accepted_tasks": len({str(row["id"]) for row in trajectories}),
        "statuses": dict(Counter(row.get("status") for row in samples)),
        "input_tokens": sum((row.get("usage") or {}).get("prompt_tokens") or 0 for row in samples),
        "cached_input_tokens": sum(cached_prompt_tokens(row.get("usage") or {}) for row in samples),
        "output_tokens": sum((row.get("usage") or {}).get("completion_tokens") or 0 for row in samples),
        "cost_usd": sum(row.get("cost_usd") or 0 for row in samples),
    }
    (out_dir / "sampling_summary.json").write_text(json.dumps(summary, indent=2))
    print("sampling summary: " + json.dumps(summary, sort_keys=True))
    return summary


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", default=str(sb_split.DEFAULT_DATASET))
    parser.add_argument("--split", default=str(sb_split.DEFAULT_SPLIT))
    parser.add_argument("--target-group", default="values-excluded")
    parser.add_argument("--ids", default="", help="comma-separated ids within the selected train-only target group")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--n", type=int, default=3, help="samples per task")
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--max-completion-tokens", type=int, default=8000)
    parser.add_argument("--max-script-chars", type=int, default=codegen_sft.DEFAULT_MAX_SCRIPT_CHARS)
    parser.add_argument("--reasoning-effort", default="max")
    parser.add_argument("--service-tier", default="default")
    parser.add_argument("--concurrency", type=int, default=4, help="simultaneous API requests")
    parser.add_argument("--execution-concurrency", type=int, default=2, help="simultaneous local script verification subprocesses")
    parser.add_argument("--contingency", type=float, default=0.20)
    parser.add_argument("--cost-ceiling", type=float, default=1.0)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--reverify-existing", action="store_true", help="local-only re-run of contract/execution gates over saved raw candidates")
    parser.add_argument("--approval-quote", default="")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.n <= 0:
        raise SystemExit("--n must be positive")
    if args.max_completion_tokens <= 0:
        raise SystemExit("--max-completion-tokens must be positive")
    if args.concurrency <= 0:
        raise SystemExit("--concurrency must be positive")
    if args.execution_concurrency <= 0:
        raise SystemExit("--execution-concurrency must be positive")
    try:
        tasks, selection = codegen_sft.select_codegen_tasks(
            args.split,
            args.dataset_dir,
            target_group=args.target_group,
            ids=args.ids,
        )
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    if not tasks:
        raise SystemExit("no train tasks selected for codegen sampling")
    prompts = render_prompts(tasks)
    plan = build_plan(tasks, prompts, selection, args)
    print_plan(plan)
    if args.reverify_existing:
        exec_sem = asyncio.Semaphore(args.execution_concurrency)
        summary = asyncio.run(reverify_saved_contract_rows(tasks, prompts, args, exec_sem))
        print("local re-verification of saved candidates: " + json.dumps(summary, sort_keys=True), flush=True)
    if not args.execute:
        return 0
    if not args.approval_quote.strip():
        raise SystemExit("--approval-quote is required with --execute")
    try:
        asyncio.run(execute_sampling(tasks, prompts, plan, args))
    except ExceptionGroup as exc:
        first = exc.exceptions[0] if exc.exceptions else exc
        raise SystemExit(
            f"sampling aborted after partial progress; rerun to resume. "
            f"first error: {type(first).__name__}: {first}"
        ) from exc
    except (RuntimeError, openai.OpenAIError) as exc:
        raise SystemExit(str(exc)) from exc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
