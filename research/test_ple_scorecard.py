"""Unit tests for the hidden-weighted PLE scorecard."""

import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

SCORECARD_PATH = str(Path(__file__).resolve().with_name("ple_scorecard.py"))
spec = importlib.util.spec_from_file_location("ple_scorecard", SCORECARD_PATH)
scorecard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scorecard)


CATALOG = {
    "tasks": [
        {"id": "m1", "domain": "Mechanical"},
        {"id": "m2", "domain": "Mechanical"},
        {"id": "e1", "domain": "Electrical"},
        {"id": "c1", "domain": "Civil"},
        {"id": "s1", "domain": "Structural"},
    ]
}
CANARY = {
    "name": "testcanary",
    "tasks": [{"id": "m1"}, {"id": "e1"}],
}


def measured(task_id, reward, cost=0.0, seconds=60):
  return {
      "task_id": task_id,
      "status": "ok",
      "kind": "ok",
      "score": reward,
      "reward": reward,
      "seconds": seconds,
      "estimated_cost_usd": {"total_if_no_cache_discount": cost},
  }


def unmeasured(task_id):
  return {
      "task_id": task_id,
      "status": "not run",
      "kind": "not run",
      "score": 0.0,
      "reward": None,
  }


class ScorecardMathTest(unittest.TestCase):
  def test_hidden_weighted_metrics_distinguish_missing_zero_from_renorm(self):
    failed = unmeasured("m2")
    failed["seconds"] = 30
    failed["estimated_cost_usd"] = {"total_if_no_cache_discount": 4.0}
    entries = [
        measured("m1", 0.5, cost=2.0, seconds=120),
        failed,
        measured("e1", 0.25, cost=1.0, seconds=60),
        measured("s1", 0.0),
    ]
    out = scorecard.summarize_task_entries(entries, CATALOG, ["m1", "e1"])

    self.assertEqual(out["measured_tasks"], 3)
    self.assertEqual(out["unmeasured_tasks"], 1)
    self.assertAlmostEqual(out["measured_mean"], 0.25)

    mech_weight = 23 / 56
    elec_weight = 18 / 56
    struct_weight = 6 / 56
    expected_contribution = mech_weight * 0.5 + elec_weight * 0.25
    expected_lower = (
        mech_weight * (0.5 / 2) + elec_weight * 0.25 + struct_weight * 0.0
    )
    expected_renorm = expected_contribution / (
        mech_weight + elec_weight + struct_weight
    )
    expected_coverage = mech_weight / 2 + elec_weight + struct_weight

    self.assertAlmostEqual(
        out["hidden_weighted_measured_contribution"], expected_contribution
    )
    self.assertAlmostEqual(
        out["hidden_weighted_full_dev_lower_bound"], expected_lower
    )
    self.assertAlmostEqual(
        out["hidden_weighted_coverage_renormalized"], expected_renorm
    )
    self.assertAlmostEqual(
        out["hidden_weighted_task_coverage"], expected_coverage
    )
    self.assertAlmostEqual(out["canary"]["mean"], 0.375)
    self.assertAlmostEqual(out["cost_total_usd"], 7.0)
    self.assertAlmostEqual(out["cost_per_measured_task_usd"], 7.0 / 3.0)

  def test_canonical_latest_uses_latest_measured_not_newer_unmeasured(self):
    group = [
        {
            "date": "2026-01-01T00:00:00Z",
            "run_dir": "old",
            "tasks": [measured("m1", 0.1)],
        },
        {
            "date": "2026-01-02T00:00:00Z",
            "run_dir": "new-unmeasured",
            "tasks": [unmeasured("m1")],
        },
        {
            "date": "2026-01-03T00:00:00Z",
            "run_dir": "new-measured",
            "tasks": [measured("m1", 0.4)],
        },
    ]
    chosen = scorecard.canonical_latest_tasks(group)
    self.assertEqual(len(chosen), 1)
    self.assertEqual(chosen[0]["reward"], 0.4)
    self.assertEqual(chosen[0]["run_dir"], "new-measured")

    group[2]["tasks"] = [unmeasured("m1")]
    chosen = scorecard.canonical_latest_tasks(group)
    self.assertEqual(chosen[0]["reward"], 0.1)
    self.assertEqual(chosen[0]["run_dir"], "old")

  def test_markdown_and_json_report_are_writable(self):
    ledger = [
        {
            "run_dir": "/x/run1",
            "submission": "sub",
            "model": "model",
            "judge_model": "judge",
            "date": "2026-01-01T00:00:00Z",
            "tasks": [measured("m1", 0.5), measured("e1", 0.25)],
        }
    ]
    built = scorecard.build_scorecard(ledger, CATALOG, CANARY)
    encoded = json.dumps(built, allow_nan=False)
    self.assertIn("hidden_weighted_full_dev_lower_bound", encoded)
    md = scorecard.markdown_report(built)
    self.assertIn("Interpretation guardrails", md)
    self.assertIn("sub", md)

    with tempfile.TemporaryDirectory() as td:
      root = Path(td)
      (root / "ledger.json").write_text(json.dumps(ledger))
      (root / "catalog.json").write_text(json.dumps(CATALOG))
      (root / "canary.json").write_text(json.dumps(CANARY))
      out = root / "scorecard.json"
      md_path = root / "scorecard.md"
      with contextlib.redirect_stdout(io.StringIO()):
        rc = scorecard.main([
            "--ledger", str(root / "ledger.json"),
            "--catalog", str(root / "catalog.json"),
            "--canary", str(root / "canary.json"),
            "--out", str(out),
            "--markdown", str(md_path),
        ])
      self.assertEqual(rc, 0)
      self.assertTrue(out.exists())
      self.assertTrue(md_path.exists())


if __name__ == "__main__":
  unittest.main()
