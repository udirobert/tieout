import copy
import unittest

from contextmax.corpus import build
from contextmax.pack import PackageIndex
from contextmax.verify import verify

from .helpers import perfect_dispositions


class VerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = build("pilot")
        cls.idx = PackageIndex(cls.pkg)
        cls.gt = cls.pkg["ground_truth"]
        cls.perfect = perfect_dispositions(cls.idx, cls.gt)

    def test_ground_truth_replay_is_accepted(self):
        result = verify(self.pkg, {"dispositions": self.perfect})
        self.assertEqual(len(result["valid"]), 18)
        self.assertEqual(len(result["rejected"]), 0)
        self.assertEqual(result["citation_valid"], result["citation_checks"])

    def test_bad_quote_is_rejected(self):
        disps = copy.deepcopy(self.perfect)
        disps[0]["evidence"][0]["quote"] = "this text is not in the package"
        result = verify(self.pkg, {"dispositions": disps})
        self.assertEqual(len(result["rejected"]), 1)
        self.assertIn("bad citation", " ".join(result["rejected"][0]["issues"]))

    def test_wrong_sum_is_rejected(self):
        disps = copy.deepcopy(self.perfect)
        matched = next(d for d in disps if d["match_set"])
        matched["match_set"][0]["amount"] += 1.0
        result = verify(self.pkg, {"dispositions": disps})
        self.assertEqual(len(result["rejected"]), 1)
        self.assertIn("does not equal bank amount", " ".join(result["rejected"][0]["issues"]))

    def test_reusing_an_invoice_is_rejected(self):
        disps = copy.deepcopy(self.perfect)
        source = next(
            d for d in disps
            if d["bank_line_id"] == "BL-000011"
        )
        duplicate = copy.deepcopy(source)
        duplicate["bank_line_id"] = "BL-000012"
        disps.append(duplicate)
        result = verify(self.pkg, {"dispositions": disps})
        rejected = {r["bank_line_id"]: r for r in result["rejected"]}
        self.assertIn("BL-000012", rejected)
        self.assertIn("already used", " ".join(rejected["BL-000012"]["issues"]))

    def test_zero_adjustment_prior_note_is_rejected(self):
        disps = copy.deepcopy(self.perfect)
        target = next(d for d in disps if d["bank_line_id"] == "BL-000025")
        target["match_set"].append(
            {
                "doc_id": "PCN-500003",
                "row_ref": "R1",
                "role": "prior_note",
                "amount": 0.0,
                "source_amount": 0.0,
                "currency": "USD",
                "fx_rate": 0.0,
            }
        )
        target["evidence"].append(
            {
                "doc_id": "PCN-500003",
                "row_ref": "R1",
                "quote": self.idx.row("PCN-500003", "R1"),
            }
        )
        result = verify(self.pkg, {"dispositions": disps})
        rejected = {r["bank_line_id"]: r for r in result["rejected"]}
        self.assertIn("BL-000025", rejected)
        self.assertIn("adds no adjustment", " ".join(rejected["BL-000025"]["issues"]))

    def test_non_queue_line_is_rejected(self):
        disps = copy.deepcopy(self.perfect)
        disps[0]["bank_line_id"] = "BL-000001"
        result = verify(self.pkg, {"dispositions": disps})
        self.assertEqual(len(result["rejected"]), 1)
        self.assertIn("not in the open queue", " ".join(result["rejected"][0]["issues"]))


if __name__ == "__main__":
    unittest.main()
