#!/usr/bin/env python3
"""Run or stage the PLE hiddenmix8 canary and refresh measurement outputs.

Safety default: ``run`` prints the exact evaluator command and exits. Pass
``--execute`` only after the user has approved the run's model and cost cap.
Stdlib only.
"""

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
  sys.path.insert(0, str(ROOT))

import ple_probe_report
import ple_scorecard

DEFAULT_CANARY = ROOT / "data" / "ple-canary-hiddenmix8.json"
DEFAULT_PLE_REPO = Path("/Users/udingethe/Dev/research/ple")
DEFAULT_RUN_ROOT = ROOT / "ple-runs"
DEFAULT_LEDGER = ROOT / "data" / "ple-ledger.json"
DEFAULT_CATALOG = ROOT / "data" / "ple-dev-catalog.json"


def load_canary(path=DEFAULT_CANARY):
  data = json.loads(Path(path).read_text())
  ids = [item["id"] for item in data.get("tasks") or [] if item.get("id")]
  if len(ids) != len(set(ids)):
    raise ValueError(f"duplicate task id in {path}")
  return data, ids


def task_arg(ids):
  return ",".join(ids)


def build_eval_command(args, ids):
  submission = Path(args.submission).expanduser().resolve()
  run_dir = Path(args.run_root).expanduser().resolve() / args.run_name
  cmd = [
      "uv", "run", "python", "eval/run.py", str(submission),
      "--tasks", task_arg(ids),
      "--out", str(run_dir),
      "--attempts", str(args.attempts),
  ]
  if args.trials:
    cmd += ["--trials", str(args.trials)]
  if args.env_file:
    cmd += ["--env-file", str(Path(args.env_file).expanduser().resolve())]
  if args.model_base_url:
    cmd += ["--model-base-url", args.model_base_url]
  if args.tasks_dir:
    cmd += ["--tasks-dir", str(Path(args.tasks_dir).expanduser().resolve())]
  if args.rebuild:
    cmd.append("--rebuild")
  if args.no_export:
    cmd.append("--no-export")
  return cmd, run_dir


def read_json_list(path):
  try:
    data = json.loads(Path(path).read_text())
  except (OSError, ValueError):
    return []
  return data if isinstance(data, list) else []


def merge_ledger_records(existing, new_records):
  """Replace records for the same run directory; append new runs."""
  merged = {}
  order = []
  for record in existing + new_records:
    key = record.get("run_dir")
    if not key:
      continue
    if key not in merged:
      order.append(key)
    merged[key] = record
  records = [merged[key] for key in order]
  records.sort(key=lambda r: (r.get("date") or "", r.get("run_dir") or ""))
  return records


def update_measurement(run_dir, ledger_path, catalog_path, canary_path):
  record = ple_probe_report.scan(Path(run_dir), None, None)
  ledger = merge_ledger_records(read_json_list(ledger_path), [record])
  ledger_path.parent.mkdir(parents=True, exist_ok=True)
  ledger_path.write_text(json.dumps(ledger, indent=2, sort_keys=True, allow_nan=False) + "\n")

  catalog = ple_scorecard.read_json(catalog_path, {}) or {}
  canary = ple_scorecard.read_json(canary_path, {}) or {}
  scorecard = ple_scorecard.build_scorecard(ledger, catalog, canary)
  scorecard_path = ledger_path.parent / "ple-scorecard.json"
  scorecard_path.write_text(
      json.dumps(scorecard, indent=2, sort_keys=True, allow_nan=False) + "\n"
  )
  markdown_path = ROOT / "out" / "ple-scorecard.md"
  markdown_path.parent.mkdir(parents=True, exist_ok=True)
  markdown_path.write_text(ple_scorecard.markdown_report(scorecard))
  return record, scorecard


def print_plan(cmd, run_dir, canary, args):
  print("hiddenmix8 canary tasks:")
  for item in canary.get("tasks") or []:
    print(f"  {item['id']}: {item.get('domain')} / {item.get('surface')}")
  print("\nevaluator command:")
  print("  " + shlex.join(cmd))
  print(f"\nrun directory: {run_dir}")
  print(f"working directory: {Path(args.ple_repo).expanduser().resolve()}")
  if not args.execute:
    print("\nDRY RUN ONLY — pass --execute after model access and budget are approved.")


def cmd_print_tasks(args):
  _canary, ids = load_canary(args.canary)
  print(task_arg(ids))
  return 0


def selected_ids(args, ids):
  if not getattr(args, "tasks", None):
    return ids
  requested = [part.strip() for part in args.tasks.split(",") if part.strip()]
  unknown = [task_id for task_id in requested if task_id not in ids]
  if unknown:
    raise SystemExit(f"tasks outside the canary: {','.join(unknown)}")
  if len(requested) != len(set(requested)):
    raise SystemExit("duplicate tasks requested")
  return requested


def cmd_run(args):
  canary, ids = load_canary(args.canary)
  ids = selected_ids(args, ids)
  cmd, run_dir = build_eval_command(args, ids)
  shown = dict(canary)
  shown["tasks"] = [
      item for item in canary.get("tasks") or [] if item.get("id") in ids
  ]
  print_plan(cmd, run_dir, shown, args)
  if not args.execute:
    return 0

  submission = Path(args.submission).expanduser().resolve()
  if not (submission / "submission.yaml").exists():
    raise SystemExit(f"missing submission.yaml: {submission}")
  ple_repo = Path(args.ple_repo).expanduser().resolve()
  if not (ple_repo / "eval" / "run.py").exists():
    raise SystemExit(f"missing eval/run.py under {ple_repo}")
  if run_dir.exists() and any(run_dir.iterdir()):
    raise SystemExit(f"refusing to reuse non-empty run directory: {run_dir}")
  run_dir.parent.mkdir(parents=True, exist_ok=True)

  proc = subprocess.run(cmd, cwd=ple_repo, check=False)
  if not (run_dir / "results.json").exists():
    raise SystemExit(
        f"evaluator exited {proc.returncode} without results.json; not updating ledger"
    )
  record, _scorecard = update_measurement(
      run_dir,
      Path(args.ledger).expanduser().resolve(),
      Path(args.catalog).expanduser().resolve(),
      Path(args.canary).expanduser().resolve(),
  )
  print(
      "\nledger updated: measured={measured} score={score} cost=${cost}".format(
          measured=sum(
              1 for task in record.get("tasks") or [] if ple_scorecard.is_measured(task)
          ),
          score=record.get("score"),
          cost=sum(
              ple_scorecard.cost_value(task) for task in record.get("tasks") or []
          ),
      )
  )
  return proc.returncode


def main(argv=None):
  parser = argparse.ArgumentParser(description=__doc__)
  parser.add_argument("--canary", type=Path, default=DEFAULT_CANARY)
  sub = parser.add_subparsers(dest="command", required=True)

  p = sub.add_parser("print-tasks", help="print the comma-separated evaluator task list")
  p.set_defaults(func=cmd_print_tasks)

  r = sub.add_parser("run", help="stage or execute one hiddenmix8 canary run")
  r.add_argument("--submission", required=True, help="submission directory containing submission.yaml")
  r.add_argument("--run-name", required=True, help="new directory name under --run-root")
  r.add_argument("--run-root", type=Path, default=DEFAULT_RUN_ROOT)
  r.add_argument("--ple-repo", type=Path, default=DEFAULT_PLE_REPO)
  r.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
  r.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
  r.add_argument("--env-file")
  r.add_argument("--model-base-url")
  r.add_argument("--tasks-dir")
  r.add_argument("--tasks", help="comma-separated subset of the canary tasks")
  r.add_argument("--trials", type=int, default=1)
  r.add_argument("--attempts", type=int, default=1)
  r.add_argument("--rebuild", action="store_true")
  r.add_argument("--no-export", action="store_true")
  r.add_argument("--execute", action="store_true", help="actually run the evaluator")
  r.set_defaults(func=cmd_run)

  args = parser.parse_args(argv)
  return args.func(args)


if __name__ == "__main__":
  raise SystemExit(main())
