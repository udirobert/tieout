import unittest

from ple_regrade_variance import compare


class RegradeVarianceTest(unittest.TestCase):
  def test_compares_sample_ranges_and_stability(self):
    catalog = {"tasks": [
        {"id": "a", "domain": "Mechanical engineering", "grading": "checks"},
        {"id": "b", "domain": "Civil engineering", "grading": "rubric"},
    ]}
    one = {"tasks": [
        {"id": "a", "claimed": 0.5, "reward": 0.5, "measured": True},
        {"id": "b", "claimed": 0.8, "reward": 0.7, "measured": True},
    ]}
    two = {"tasks": [
        {"id": "a", "claimed": 0.5, "reward": 0.5, "measured": True},
        {"id": "b", "claimed": 0.8, "reward": 0.4, "measured": True},
    ]}
    out = compare([("one", one), ("two", two)], catalog)
    rows = {x["id"]: x for x in out["tasks"]}
    self.assertTrue(rows["a"]["stable"])
    self.assertFalse(rows["b"]["stable"])
    self.assertAlmostEqual(rows["b"]["sample_mean"], 0.55)
    self.assertAlmostEqual(rows["b"]["sample_range"], 0.3)
    self.assertEqual(out["stable_tasks"], 1)
    self.assertEqual(out["variable_tasks"], 1)


if __name__ == "__main__":
  unittest.main()
