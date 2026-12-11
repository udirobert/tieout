import unittest

from contextmax.corpus import build
from contextmax.pack import PackageIndex


class PackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pkg = build("pilot")
        cls.idx = PackageIndex(cls.pkg)

    def test_exact_row_quote_resolves(self):
        bl = self.idx.bank_lines["BL-000009"]
        text = self.idx.row(bl["doc_id"], bl["row_ref"])
        result = self.idx.quote(bl["doc_id"], bl["row_ref"], text)
        self.assertTrue(result.ok, result.detail)

    def test_whitespace_is_normalized(self):
        bl = self.idx.bank_lines["BL-000009"]
        text = self.idx.row(bl["doc_id"], bl["row_ref"])
        odd = "   " + "   ".join(text.split()) + "  "
        self.assertTrue(self.idx.quote(bl["doc_id"], bl["row_ref"], odd).ok)

    def test_wrong_row_is_rejected(self):
        bl = self.idx.bank_lines["BL-000009"]
        text = self.idx.row(bl["doc_id"], bl["row_ref"])
        result = self.idx.quote(bl["doc_id"], "R0001", text)
        self.assertFalse(result.ok)

    def test_short_quote_is_rejected(self):
        bl = self.idx.bank_lines["BL-000009"]
        result = self.idx.quote(bl["doc_id"], bl["row_ref"], "10500")
        self.assertFalse(result.ok)

    def test_unknown_document_is_rejected(self):
        result = self.idx.quote("NOPE-1", "R1", "a sufficiently long quote")
        self.assertFalse(result.ok)

    def test_pack_row_label_prefix_is_accepted(self):
        bl = self.idx.bank_lines["BL-000009"]
        text = self.idx.row(bl["doc_id"], bl["row_ref"])
        labeled = f"{bl['row_ref']}: {text}"
        result = self.idx.quote(bl["doc_id"], bl["row_ref"], labeled)
        self.assertTrue(result.ok, result.detail)

    def test_pack_has_queue_at_end(self):
        text = self.idx.pack_text
        tail = text[-8000:]
        self.assertIn("=== DOC QUEUE-", tail)
        self.assertIn("| exception_queue ===", tail)
        self.assertGreater(tail.rfind("=== DOC QUEUE-"), len(tail) - 4000)


if __name__ == "__main__":
    unittest.main()
