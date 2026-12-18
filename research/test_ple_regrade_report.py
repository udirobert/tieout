import unittest

from ple_regrade_report import summarize


class RegradeReportTest(unittest.TestCase):
  def test_classifies_exact_changed_and_artifact_rows(self):
    catalog = {"tasks": [
        {"id": "a", "domain": "Mechanical engineering", "grading": "checks"},
        {"id": "b", "domain": "Civil engineering", "grading": "rubric"},
        {"id": "c", "domain": "Electrical engineering", "grading": "checks"},
        {"id": "b2", "domain": "Civil engineering", "grading": "rubric"},
    ]}
    results = {"complete": True, "tasks": [
        {"id": "a", "claimed": 0.5, "reward": 0.5, "score": 0.5, "measured": True, "kind": "ok"},
        {"id": "b", "claimed": 0.8, "reward": 0.6, "score": 0.6, "measured": True, "kind": "ok"},
        {"id": "c", "claimed": 0.0, "reward": None, "score": 0.0, "measured": True, "kind": "artifact"},
        {"id": "b2", "claimed": 0.4, "reward": None, "score": 0.0, "measured": False, "kind": "ok"},
    ]}
    out = summarize(results, catalog)
    self.assertEqual(out["grading"]["checks"]["exact"], 1)
    self.assertEqual(out["grading"]["checks"]["artifact_ungraded"], 1)
    self.assertEqual(out["grading"]["rubric"]["changed"], 1)
    self.assertEqual(out["grading"]["rubric"]["pending"], 1)
    self.assertAlmostEqual(out["raw_mean_zero_ungraded"], 1.1 / 4)
    row = {x["id"]: x for x in out["comparisons"]}["b"]
    self.assertAlmostEqual(row["delta"], -0.2)
    self.assertFalse(row["exact"])


if __name__ == "__main__":
  unittest.main()
