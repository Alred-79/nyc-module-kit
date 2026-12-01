import json
import tempfile
import unittest

import card

ROWS = [
    {"tree_id": "1", "bin": "4052307", "spc_common": "red maple", "status": "Alive", "created_at": "2015-08-27"},
    {"tree_id": "2", "bin": "4052307", "spc_common": "<b>oak</b>", "status": "Alive", "created_at": "2015-08-27"},
]


class TreeCard(unittest.TestCase):
    def ask(self, rows):
        with tempfile.TemporaryDirectory() as root:
            return card.trees_near("4022210001", fetcher=lambda url: json.dumps(rows).encode(), root=root)

    def test_answer_carries_stamped_evidence(self):
        result = self.ask(ROWS)
        self.assertEqual(result["answer"]["red maple"], 1)
        self.assertEqual(len(result["evidence"]), 2)
        self.assertTrue(result["evidence"][0]["raw_hash"].startswith("sha256:"))

    def test_no_rows_is_unknown(self):
        self.assertEqual(self.ask([])["answer"], "UNKNOWN")

    def test_bad_bbl_is_unknown(self):
        self.assertEqual(card.trees_near("abc")["answer"], "UNKNOWN")

    def test_card_escapes_source_text(self):
        page = card.card_html("<script>", self.ask(ROWS))
        self.assertNotIn("<script>", page)
        self.assertNotIn("<b>oak</b>", page)


if __name__ == "__main__":
    unittest.main()
