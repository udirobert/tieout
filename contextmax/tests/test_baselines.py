import unittest

from contextmax.baselines import (
    baseline_per_document,
    baseline_retrieval,
    baseline_rules,
)
from contextmax.corpus import build
from contextmax.pack import PackageIndex
from contextmax.score import score


class BaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = build("pilot")
        cls.idx = PackageIndex(cls.pkg)
        cls.gt = cls.pkg["ground_truth"]
        cls.rules = score("A0", cls.pkg, cls.idx, cls.gt, baseline_rules(cls.pkg, cls.idx))
        cls.docs = score("A1", cls.pkg, cls.idx, cls.gt, baseline_per_document(cls.pkg, cls.idx))
        cls.r5 = score("A2_5", cls.pkg, cls.idx, cls.gt, baseline_retrieval(cls.pkg, cls.idx, 5))
        cls.r10 = score("A2_10", cls.pkg, cls.idx, cls.gt, baseline_retrieval(cls.pkg, cls.idx, 10))

    def test_rule_engine_misses_all_cross_document_families(self):
        self.assertEqual(self.rules["positives"]["cross_doc_caught"], 0)

    def test_rule_engine_finds_exact_subset(self):
        self.assertEqual(self.rules["positives"]["exact_subset_caught"], 1)

    def test_per_document_misses_all_cross_document_families(self):
        self.assertEqual(self.docs["positives"]["cross_doc_caught"], 0)
        self.assertEqual(self.docs["positives"]["exact_subset_caught"], 0)

    def test_retrieval_is_stronger_but_not_complete(self):
        self.assertGreater(self.r10["positives"]["cross_doc_caught"], 0)
        self.assertLess(
            self.r10["positives"]["cross_doc_caught"],
            self.r10["positives"]["cross_doc"],
        )
        self.assertGreaterEqual(
            self.r10["positives"]["cross_doc_caught"],
            self.r5["positives"]["cross_doc_caught"],
        )

    def test_all_baselines_keep_controls(self):
        for s in (self.rules, self.docs, self.r5, self.r10):
            self.assertEqual(s["controls"]["correct"], s["controls"]["total"])
            self.assertEqual(s["controls"]["escapes"], [])

    def test_baseline_citations_resolve(self):
        for s in (self.rules, self.docs, self.r5, self.r10):
            self.assertEqual(
                s["verifier"]["citation_valid"], s["verifier"]["citation_checks"]
            )

    def test_retry_duplicate_line_is_not_caught(self):
        for s in (self.rules, self.docs, self.r5, self.r10):
            self.assertEqual(s["exceptions"]["caught"], 0)


if __name__ == "__main__":
    unittest.main()
