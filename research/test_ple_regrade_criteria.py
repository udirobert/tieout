import json
import tempfile
import unittest
from pathlib import Path

from ple_regrade_criteria import compare_results


class RegradeCriteriaTest(unittest.TestCase):
  def write_run(self, root, name, score, grades):
    trial = root / f"{name}-run" / "attempt1" / "jobs" / "dev" / "task__abc" / "verifier"
    trial.mkdir(parents=True)
    (trial / "grade.json").write_text(json.dumps({"grades": grades}))
    results = root / f"{name}-run" / "results.json"
    results.write_text(json.dumps({"tasks": [{
        "id": "task", "reward": score, "measured": True,
        "trial": "attempt1/jobs/dev/task__abc",
    }]}))
    return results

  def test_compares_pass_flips(self):
    with tempfile.TemporaryDirectory() as tmp:
      root = Path(tmp)
      a = self.write_run(root, "a", 0.5, [
          {"index": 0, "passed": True, "score": 1, "weight": 2, "evidence": "ea", "reason": "ra"},
          {"index": 1, "passed": False, "score": 0, "weight": 3},
      ])
      b = self.write_run(root, "b", 1.0, [
          {"index": 0, "passed": True, "score": 1, "weight": 2},
          {"index": 1, "passed": True, "score": 1, "weight": 3, "evidence": "eb", "reason": "rb"},
      ])
      out = compare_results([a, b])
      self.assertEqual(out["totals"]["criteria"], 2)
      self.assertEqual(out["totals"]["flips"], 1)
      self.assertEqual(out["totals"]["flip_weight"], 3.0)
      row = out["tasks"][0]["flip_rows"][0]
      self.assertEqual(row["index"], 1)
      self.assertFalse(row["a_passed"])
      self.assertTrue(row["b_passed"])


if __name__ == "__main__":
  unittest.main()
