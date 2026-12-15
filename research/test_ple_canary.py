"""Unit tests for the hiddenmix8 canary runner plumbing."""

import contextlib
import importlib.util
import io
import json
import tempfile
import types
import unittest
from pathlib import Path

CANARY_PATH = str(Path(__file__).resolve().with_name("ple_canary.py"))
spec = importlib.util.spec_from_file_location("ple_canary", CANARY_PATH)
canary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(canary)


class CanaryRunnerTest(unittest.TestCase):
  def test_canary_config_has_eight_unique_tasks_and_hiddenmix_bias(self):
    data, ids = canary.load_canary(canary.DEFAULT_CANARY)
    self.assertEqual(len(ids), 8)
    self.assertEqual(len(set(ids)), 8)
    domains = [item["domain"] for item in data["tasks"]]
    self.assertEqual(domains.count("mechanical"), 3)
    self.assertEqual(domains.count("electrical"), 3)
    self.assertEqual(domains.count("civil"), 1)
    self.assertEqual(domains.count("structural"), 1)

  def test_build_eval_command_is_exact_and_dry_run_safe(self):
    args = types.SimpleNamespace(
        submission="/tmp/submission",
        run_root="/tmp/runs",
        run_name="case",
        attempts=1,
        trials=1,
        env_file="/tmp/env",
        model_base_url=None,
        tasks_dir=None,
        rebuild=False,
        no_export=True,
        ple_repo="/tmp/ple",
    )
    cmd, run_dir = canary.build_eval_command(args, ["a", "b"])
    self.assertEqual(
        cmd[:6],
        [
            "uv", "run", "python", "eval/run.py",
            str(Path("/tmp/submission").resolve()), "--tasks",
        ],
    )
    self.assertIn("a,b", cmd)
    self.assertIn("--no-export", cmd)
    self.assertEqual(str(run_dir), str(Path("/tmp/runs/case").resolve()))

    args.execute = False
    args.canary = canary.DEFAULT_CANARY
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
      rc = canary.cmd_run(args)
    self.assertEqual(rc, 0)
    self.assertIn("DRY RUN ONLY", buf.getvalue())

  def test_task_subset_is_validated_against_canary(self):
    args = types.SimpleNamespace(
        tasks="fire-test-validation-memo,mv-conveyance-study"
    )
    self.assertEqual(
        canary.selected_ids(args, ["fire-test-validation-memo", "mv-conveyance-study"]),
        ["fire-test-validation-memo", "mv-conveyance-study"],
    )
    bad = types.SimpleNamespace(tasks="fire-test-validation-memo,not-a-task")
    with self.assertRaises(SystemExit):
      canary.selected_ids(bad, ["fire-test-validation-memo"])

  def test_merge_ledger_replaces_same_run_and_sorts(self):
    old = [
        {"run_dir": "/r/b", "date": "2026-01-02", "score": 1},
        {"run_dir": "/r/a", "date": "2026-01-01", "score": 1},
    ]
    new = [{"run_dir": "/r/b", "date": "2026-01-02", "score": 2}]
    merged = canary.merge_ledger_records(old, new)
    self.assertEqual([r["run_dir"] for r in merged], ["/r/a", "/r/b"])
    self.assertEqual(merged[1]["score"], 2)

  def test_print_tasks_cli(self):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
      rc = canary.main(["print-tasks"])
    self.assertEqual(rc, 0)
    self.assertEqual(len(buf.getvalue().strip().split(",")), 8)


if __name__ == "__main__":
  unittest.main()
