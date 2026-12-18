import json
import tempfile
import unittest
from pathlib import Path

from ple_regrade_stability import stability


class RegradeStabilityTest(unittest.TestCase):
  def write_run(self, root, name, grades):
    trial = root / name / "attempt1" / "jobs" / "dev" / "task__abc" / "verifier"
    trial.mkdir(parents=True)
    (trial / "grade.json").write_text(json.dumps({"grades": grades}))
    results = root / name / "results.json"
    results.write_text(json.dumps({"tasks": [{
        "id": "task", "reward": 0.5, "measured": True,
        "trial": "attempt1/jobs/dev/task__abc",
    }]}))
    return results

  def test_counts_mixed_passes_as_unstable(self):
    with tempfile.TemporaryDirectory() as tmp:
      root = Path(tmp)
      paths = []
      for n, passed in enumerate([True, True, False]):
        paths.append(self.write_run(root, f"r{n}", [
            {"index": 0, "passed": passed, "score": int(passed), "weight": 4},
            {"index": 1, "passed": False, "score": 0, "weight": 6},
        ]))
      out = stability(paths)
      self.assertEqual(out["totals"]["criteria"], 2)
      self.assertEqual(out["totals"]["unstable_criteria"], 1)
      self.assertEqual(out["totals"]["unstable_weight"], 4.0)
      self.assertEqual(out["totals"]["pass_count_distribution"], {"0": 1, "2": 1})


if __name__ == "__main__":
  unittest.main()
