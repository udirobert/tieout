#!/usr/bin/env python3
"""Extract a compact experiment-ledger record from a PLE eval run directory."""

import argparse
import json
import math
import re
import sys
from pathlib import Path


def read_json(path):
  try:
    return json.loads(path.read_text())
  except (OSError, ValueError):
    return {}


def money(tokens, price_per_million):
  if price_per_million is None:
    return None
  return round(tokens * price_per_million / 1_000_000, 6)


def official_stage2_cost(input_tokens, cached_tokens, output_tokens, prices):
  """Projects aggregate task tokens onto one organizer-fixed Stage-2 price.

  `input_tokens` is the provider-reported total prompt/input count, which
  includes cached input. Models whose official table marks cached input as N/A
  are conservatively billed for all input at the uncached rate.
  """
  cached = max(0, min(cached_tokens, input_tokens))
  uncached = max(0, input_tokens - cached)
  cached_price = prices.get("cached_input")
  input_cost = uncached * prices["input"] / 1_000_000
  if cached_price is None:
    input_cost += cached * prices["input"] / 1_000_000
  else:
    input_cost += cached * cached_price / 1_000_000
  return round(input_cost + output_tokens * prices["output"] / 1_000_000, 6)


def stage2_cost_projections(input_tokens, cached_tokens, output_tokens):
  """Projects one token footprint across every official Stage-2 model."""
  return {
      model: official_stage2_cost(
          input_tokens, cached_tokens, output_tokens, prices
      )
      for model, prices in OFFICIAL_STAGE2_PRICES.items()
  }


EVENT_KEYS = (
    "verifier_empty",
    "deliverable_missing_events",
    "artifact_format_gap_events",
    "rate_limit_events",
    "verifier_pass_events",
    "verifier_rounds",
    "compaction_events",
    "mcp_blocked_events",
)


# Organizer-fixed Stage-2 prices, USD per 1M tokens. Source: official Kaggle
# discussion #761530 (2026-11-24), which says these prices remain fixed for the
# competition even if promotional pricing changes. `cached_input=None` means
# the table says cached input is not applicable; conservatively bill all input
# at the uncached input rate.
OFFICIAL_STAGE2_PRICES = {
    "google-cloud/gemini-4-carbon": {
        "input": 4.00,
        "output": 20.00,
        "cached_input": 0.20,
    },
    "google-cloud/gemini-4-neon": {
        "input": 3.00,
        "output": 15.00,
        "cached_input": 0.15,
    },
    "google-cloud/gemini-4-hydrogen": {
        "input": 1.50,
        "output": 7.50,
        "cached_input": 0.075,
    },
    "google-cloud/gemini-4-argon": {
        "input": 4.00,
        "output": 20.00,
        "cached_input": 0.20,
    },
    "google-cloud/gemini-3.8-flash": {
        "input": 1.50,
        "output": 7.50,
        "cached_input": 0.15,
    },
    "google-cloud/gemini-3.1-pro-preview": {
        "input": 2.00,
        "output": 12.00,
        "cached_input": 0.20,
    },
    "google-cloud/gemma-4-26b": {
        "input": 0.15,
        "output": 0.60,
        "cached_input": 0.015,
    },
    "google-cloud/claude-opus-5-5": {
        "input": 4.00,
        "output": 20.00,
        "cached_input": 0.20,
    },
    "google-cloud/gpt-oss-120b": {
        "input": 0.09,
        "output": 0.36,
        "cached_input": None,
    },
    "google-cloud/glm-5.2": {
        "input": 1.40,
        "output": 4.40,
        "cached_input": 0.14,
    },
    "google-cloud/llama-4-maverick": {
        "input": 0.35,
        "output": 1.15,
        "cached_input": None,
    },
}

STAGE2_COST_PROJECTION_META = {
    "source": "organizer-fixed pricing table in Kaggle discussion #761530",
    "method": (
        "total input tokens include cached input; cost is uncached input at "
        "the input rate plus cached input at the cached-input rate plus output "
        "at the output rate. Models marked N/A for cached input are billed "
        "conservatively at the full input rate for every input token."
    ),
    "gemini_pro_tier_note": (
        "gemini-3.1-pro-preview uses the <=200k base tier because the ledger "
        "aggregates tokens across calls and cannot reconstruct per-call tier "
        "crossing; Harness v2 proactive compaction makes >200k calls unlikely."
    ),
}


def log_events(*paths):
  lines = []
  for path in paths:
    try:
      lines += path.read_text(errors="replace").splitlines()
    except OSError:
      continue
  return {
      "verifier_empty": sum(
          1 for line in lines if re.fullmatch(r"harness: verifier:\s*", line)
      ),
      "deliverable_missing_events": sum(
          1 for line in lines if line.startswith(("deliverables missing:", "harness: deliverables missing:"))
      ),
      "artifact_format_gap_events": sum(
          1 for line in lines if line.startswith(("artifact format gaps:", "harness: artifact format gaps:"))
      ),
      "rate_limit_events": sum(
          "RateLimitError" in line or "429" in line for line in lines
      ),
      "verifier_pass_events": sum(
          1
          for line in lines
          if re.match(
              r"^harness: verifier:\s*[*_.\s]*PASS\b", line, re.IGNORECASE
          )
      ),
      "verifier_rounds": sum(
          1 for line in lines if line.startswith("harness: verifier:")
      ),
      "compaction_events": sum(
          "context full:" in line or "proactive compact:" in line
          for line in lines
      ),
      "mcp_blocked_events": sum(
          "read-only phase cannot invoke mutating MCP tool" in line
          for line in lines
      ),
  }


def finite(value):
  """Returns `value` unchanged, or None when it is a non-finite float."""
  if isinstance(value, float) and not math.isfinite(value):
    return None
  return value


def checks_section(trial_dir):
  """Builds the deterministic-checks record for a trial, or None.

  Present when the verifier wrote metrics.json or paper_score.json (the
  checks/checks-judge graders); rubric tasks get None.
  """
  metrics = read_json(trial_dir / "verifier" / "metrics.json")
  paper_score = read_json(trial_dir / "verifier" / "paper_score.json")
  if not metrics and not paper_score:
    return None
  register = metrics.get("register")
  cost = metrics.get("installed_cost")
  cost_is_inf = isinstance(cost, float) and not math.isfinite(cost)
  replay_marker = trial_dir / "verifier" / "REPLAY_SOURCE.txt"
  measurement_source = (
      "manual_deterministic_replay" if replay_marker.exists() else "evaluator"
  )
  return {
      "measurement_source": measurement_source,
      "officially_measured": measurement_source == "evaluator",
      "parse_ok": metrics.get("parse_ok"),
      "mean_p": metrics.get("mean_p"),
      "hard_rate": metrics.get("hard_rate"),
      "objective_raw": metrics.get("objective_raw"),
      "objective_paid": metrics.get("objective_paid"),
      "installed_cost": finite(cost),
      "installed_cost_is_inf": cost_is_inf,
      "feasible_all_scenarios": metrics.get("feasible_all_scenarios"),
      "register": {
          key: register.get(key)
          for key in (
              "rows_filed",
              "neutral_rows",
              "wrong_rows",
              "recall_hard",
              "recall_all",
              "precision",
          )
      }
      if isinstance(register, dict)
      else None,
      "scenario_count": len(metrics.get("scenarios") or {}),
      "paper_reward": paper_score.get("reward"),
  }


def task_record(
    run_dir, task, input_price, output_price, cache_read_multiplier=None
):
  trial = task.get("trial") or ""
  trial_dir = run_dir / trial
  grade = read_json(trial_dir / "verifier" / "grade.json")
  capture = read_json(trial_dir / "deliverables" / "capture.json")
  trajectory = read_json(trial_dir / "agent" / "trajectory.json")
  events = log_events(
      trial_dir / "agent" / "plan-verify.txt",
      trial_dir / "verifier" / "verifier.log",
  )
  tokens = task.get("tokens") or {}
  input_tokens = int(tokens.get("input") or 0)
  cached_tokens = int(tokens.get("cache") or 0)
  output_tokens = int(tokens.get("output") or 0)
  grades = grade.get("grades") if isinstance(grade.get("grades"), list) else []
  files = capture.get("files") if isinstance(capture.get("files"), dict) else {}
  record = {
      "task_id": task.get("id"),
      "trial": trial,
      "status": task.get("status"),
      "kind": task.get("kind"),
      "score": task.get("score"),
      "reward": task.get("reward"),
      "seconds": task.get("seconds"),
      "tokens": {
          "input": input_tokens,
          "cached_input": cached_tokens,
          "output": output_tokens,
          "cache_share": round(cached_tokens / input_tokens, 6)
          if input_tokens
          else None,
      },
      "estimated_cost_usd": {
          "input_if_no_cache_discount": money(input_tokens, input_price),
          "output_list_price": money(output_tokens, output_price),
      },
      "stage2_cost_projection_usd": stage2_cost_projections(
          input_tokens, cached_tokens, output_tokens
      ),
      "judge": {
          "model": grade.get("judge_model"),
          "method": grade.get("grading_method"),
          "weighted_points": grade.get("weighted_points"),
          "possible_weighted_points": grade.get("possible_weighted_points"),
          "criteria_passed": sum(1 for item in grades if item.get("passed")),
          "criteria_total": len(grades),
      },
      "artifacts": {
          "file_count": len(files),
          "bytes": sum(int(item.get("bytes") or 0) for item in files.values()),
      },
      "trajectory_steps": len(trajectory.get("steps") or [])
      if isinstance(trajectory, dict)
      else None,
      "checks": checks_section(trial_dir),
      "events": events,
  }
  all_input = record["estimated_cost_usd"]["input_if_no_cache_discount"]
  output_cost = record["estimated_cost_usd"]["output_list_price"]
  record["estimated_cost_usd"]["total_if_no_cache_discount"] = (
      round(all_input + output_cost, 6)
      if all_input is not None and output_cost is not None
      else None
  )
  record["estimated_cost_usd"]["total_if_cached_input_free"] = (
      round(
          (input_tokens - cached_tokens) * input_price / 1_000_000
          + output_tokens * output_price / 1_000_000,
          6,
      )
      if input_price is not None and output_price is not None
      else None
  )
  record["estimated_cost_usd"]["total_if_cached_input_at_cache_rate"] = (
      round(
          (input_tokens - cached_tokens) * input_price / 1_000_000
          + cached_tokens * input_price * cache_read_multiplier / 1_000_000
          + output_tokens * output_price / 1_000_000,
          6,
      )
      if input_price is not None
      and output_price is not None
      and cache_read_multiplier is not None
      else None
  )
  return record


# USD per 1M input / output tokens, conservative uncached accounting; used
# per-run only when the CLI prices are not passed. Frontier Gemini/Claude
# values are the live SandBase model-card prices observed 2026-12-13; cheap
# open-model values are the Baseten/Nebius estimates already used by the
# campaign ledger.
MODEL_DEFAULT_PRICES = {
    "gpt-oss-120b": (0.10, 0.50),
    "deepseek-v4.1-flash": (0.30, 1.20),
    "glm-5.3-flash": (0.15, 0.50),
    "glm-5.2": (1.40, 4.40),
    "gemini-3.8-flash": (1.50, 7.50),
    "gemini-4-hydrogen": (1.50, 7.50),
    "gemini-4-carbon": (4.00, 20.00),
    "gemini-4-neon": (3.00, 15.00),
    "claude-opus-5-5": (4.00, 20.00),
}

# Cache-read multipliers relative to uncached input price. Nebius rates are
# GLM-5.2 $0.14/$1.40, DeepSeek-V4.1-Flash $0.006/$0.30, and GLM-5.3-Flash
# $0.03/$0.15 per million; SandBase frontier multipliers were observed
# 2026-12-13. Cached tokens still cost money; treating them as free is an
# optimistic lower bound only.
MODEL_DEFAULT_CACHE_READ_MULTIPLIERS = {
    "deepseek-v4.1-flash": 0.02,
    "glm-5.3-flash": 0.20,
    "glm-5.2": 0.10,
    "gemini-3.8-flash": 0.10,
    "gemini-4-hydrogen": 0.05,
    "gemini-4-carbon": 0.05,
    "gemini-4-neon": 0.05,
    "claude-opus-5-5": 0.05,
}


def default_prices(model):
  """Per-model price lookup keyed on a substring of the model string."""
  name = (model or "").lower()
  for key, prices in MODEL_DEFAULT_PRICES.items():
    if key in name:
      return prices
  return None, None


def default_cache_read_multiplier(model):
  """Per-model cache-read multiplier lookup keyed on the model string."""
  name = (model or "").lower()
  for key, multiplier in MODEL_DEFAULT_CACHE_READ_MULTIPLIERS.items():
    if key in name:
      return multiplier
  return None


def budget_watch_prices(run_dir):
  """Reads watcher-configured prices for provider-specific local spend.

  The same model alias can be routed to different upstreams (for example
  Baseten versus Nebius `gpt-oss-120b`) with different prices. Budget watcher
  logs are therefore stronger provenance than model-name defaults when they
  are pulled with a run. Returns `(input_price, output_price,
  cache_read_multiplier)`, with missing values as None.
  """
  name = run_dir.name + ".budget.log"
  candidates = (run_dir / name, run_dir.parent / name)
  first = ""
  for candidate in candidates:
    try:
      with candidate.open(encoding="utf-8") as handle:
        first = handle.readline()
    except OSError:
      continue
    if first:
      break
  if not first:
    return None, None, None

  def number(field):
    match = re.search(rf"\b{field}=([0-9.]+)", first)
    return float(match.group(1)) if match else None

  input_price = number("in_price")
  output_price = number("out_price")
  cached = re.search(r"\bcached_price=([0-9.]+|None)", first)
  multiplier = None
  if cached and cached.group(1) != "None" and input_price:
    multiplier = float(cached.group(1)) / input_price
  return input_price, output_price, multiplier


def scan(run_dir, input_price, output_price):
  results = read_json(run_dir / "results.json")
  watch_in, watch_out, watch_cache_multiplier = budget_watch_prices(run_dir)
  if input_price is None:
    input_price = watch_in
  if output_price is None:
    output_price = watch_out
  if input_price is None or output_price is None:
    in_def, out_def = default_prices(results.get("model"))
    if input_price is None:
      input_price = in_def
    if output_price is None:
      output_price = out_def
  cache_read_multiplier = watch_cache_multiplier
  if cache_read_multiplier is None:
    cache_read_multiplier = default_cache_read_multiplier(results.get("model"))
  return {
      "run_dir": str(run_dir),
      "submission": results.get("submission"),
      "model": results.get("model"),
      "judge_model": results.get("judge_model"),
      "date": results.get("date"),
      "score": results.get("score"),
      "complete": results.get("complete"),
      "tasks_revision": results.get("tasks_revision"),
      "stage2_cost_projection_meta": STAGE2_COST_PROJECTION_META,
      "tasks": [
          task_record(
              run_dir, task, input_price, output_price, cache_read_multiplier
          )
          for task in results.get("tasks") or []
      ],
  }


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("run_dirs", nargs="+", type=Path)
  parser.add_argument("--input-price-per-million", type=float)
  parser.add_argument("--output-price-per-million", type=float)
  parser.add_argument("--out", type=Path, help="write JSON ledger records here")
  args = parser.parse_args(argv)
  records = [
      scan(
          run_dir,
          args.input_price_per_million,
          args.output_price_per_million,
      )
      for run_dir in args.run_dirs
  ]
  text = json.dumps(records, indent=2, sort_keys=True, allow_nan=False) + "\n"
  if args.out:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
  sys.stdout.write(text)
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
