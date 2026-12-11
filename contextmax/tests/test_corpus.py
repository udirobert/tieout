import unittest

from contextmax.corpus import build


class CorpusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = build("pilot")
        cls.gt = cls.pkg["ground_truth"]

    def test_manifest_is_deterministic(self):
        again = build("pilot")
        self.assertEqual(self.pkg["manifest"], again["manifest"])
        self.assertEqual(
            self.pkg["manifest"]["pack_sha256"],
            again["manifest"]["pack_sha256"],
        )

    def test_queue_matches_ground_truth(self):
        self.assertEqual(sorted(self.gt["queue"]), sorted(self.pkg["queue"]))
        self.assertEqual(len(self.pkg["queue"]), 18)

    def test_expected_families_exist(self):
        families = {d["family"] for d in self.gt["dispositions"].values()}
        for name in (
            "credit_note_offset",
            "contract_amendment",
            "retry_duplicate",
            "fx_settlement",
            "installment_partial",
            "cross_entity_on_behalf",
            "prior_close_carryforward",
            "intercompany_netting",
            "exact_subset",
            "control",
        ):
            self.assertIn(name, families)

    def test_one_true_exception(self):
        exceptions = [
            d for d in self.gt["dispositions"].values()
            if d["status"] == "exception"
        ]
        self.assertEqual(len(exceptions), 1)
        self.assertEqual(exceptions[0]["family"], "retry_duplicate")

    def test_controls_cover_benign_types(self):
        controls = self.gt["controls"]
        self.assertGreaterEqual(len(controls), 8)
        expected = {v["expected"] for v in controls.values()}
        self.assertEqual(expected, {"matched", "cleared"})

    def test_every_open_item_reference_is_unique(self):
        refs = [o["ref"] for o in self.pkg["open_items"]]
        self.assertEqual(len(refs), len(set(refs)))


if __name__ == "__main__":
    unittest.main()
