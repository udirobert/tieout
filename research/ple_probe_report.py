#!/usr/bin/env python3
"""Extract a compact experiment-ledger record from a PLE eval run directory."""

import argparse
import json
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


def log_events(path):
  try:
    lines = path.read_text(errors="replace").splitlines()
  except OSError:
    return {
        "verifier_empty": 0,
        "deliverable_missing_events": 0,
        "artifact_format_gap_events": 0,
        "rate_limit_events": 0,
    }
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
  }


def task_record(run_dir, task, input_price, output_price):
  trial = task.get("trial") or ""
  trial_dir = run_dir / trial
  grade = read_json(trial_dir / "verifier" / "grade.json")
  capture = read_json(trial_dir / "deliverables" / "capture.json")
  trajectory = read_json(trial_dir / "agent" / "trajectory.json")
  events = log_events(trial_dir / "agent" / "plan-verify.txt")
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
  return record


def scan(run_dir, input_price, output_price):
  results = read_json(run_dir / "results.json")
  return {
      "run_dir": str(run_dir),
      "submission": results.get("submission"),
      "model": results.get("model"),
      "judge_model": results.get("judge_model"),
      "date": results.get("date"),
      "score": results.get("score"),
      "complete": results.get("complete"),
      "tasks_revision": results.get("tasks_revision"),
      "tasks": [
          task_record(run_dir, task, input_price, output_price)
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
  text = json.dumps(records, indent=2, sort_keys=True) + "\n"
  if args.out:
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
  sys.stdout.write(text)
  return 0


if __name__ == "__main__":
  raise SystemExit(main())
