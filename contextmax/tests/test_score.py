import copy
import unittest

from contextmax.baselines import run_all
from contextmax.corpus import build
from contextmax.pack import PackageIndex
from contextmax.run import _decision
from contextmax.score import compare, score

from .helpers import perfect_dispositions


class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = build("pilot")
        cls.idx = PackageIndex(cls.pkg)
        cls.gt = cls.pkg["ground_truth"]
        cls.perfect_disps = perfect_dispositions(cls.idx, cls.gt)
        cls.perfect = score("W", cls.pkg, cls.idx, cls.gt, cls.perfect_disps)
        cls.arms = {
            name: score(name, cls.pkg, cls.idx, cls.gt, disps)
            for name, disps in run_all(cls.pkg, cls.idx).items()
        }
        cls.arms["W"] = cls.perfect
        cls.comparison = compare(cls.arms)

    def test_perfect_arm_is_exact_everywhere(self):
        s = self.perfect
        self.assertEqual(s["exact_set_correct"], s["queue"])
        self.assertEqual(s["positives"]["cross_doc_caught"], s["positives"]["cross_doc"])
        self.assertEqual(s["positives"]["exact_subset_caught"], 1)
        self.assertEqual(s["exceptions"]["caught"], s["exceptions"]["total"])
        self.assertEqual(s["controls"]["escapes"], [])
        self.assertEqual(s["verifier"]["rejected"], 0)
        self.assertEqual(s["verifier"]["citation_validity"], 1.0)

    def test_perfect_arm_has_novel_cross_document_catches(self):
        novel = self.comparison["W"]["novel"]
        self.assertIn("BL-000013", novel["cross_doc"])
        self.assertIn("BL-000016", novel["cross_doc"])
        self.assertIn("BL-000012", novel["exceptions"])

    def test_decision_go_for_perfect_arm(self):
        decision = _decision(self.arms, self.comparison, ["W"])
        self.assertEqual(decision["status"], "GO")

    def test_decision_no_go_when_a_control_escapes(self):
        arms = copy.deepcopy(self.arms)
        arms["W"] = copy.deepcopy(self.perfect)
        arms["W"]["controls"]["escapes"] = [{"bank_line_id": "BL-000020"}]
        decision = _decision(arms, self.comparison, ["W"])
        self.assertEqual(decision["status"], "NO-GO")
        self.assertTrue(any("control" in r for r in decision["reasons"]))

    def test_decision_no_go_without_novelty(self):
        weak = copy.deepcopy(self.arms)
        weak["W"] = copy.deepcopy(self.perfect)
        for s in weak.values():
            s["caught_cross_doc_ids"] = []
        comparison = compare(weak)
        decision = _decision(weak, comparison, ["W"])
        self.assertEqual(decision["status"], "NO-GO")


if __name__ == "__main__":
    unittest.main()
