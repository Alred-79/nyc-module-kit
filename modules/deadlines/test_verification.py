import unittest
from copy import deepcopy

from verification import verify_summons


KEY = "hmac-sha256:" + "a" * 64  # Synthetic hash, never a person's summons.
BASE_REPORT = {
    "report_id": "synthetic-report", "kind": "summons",
    "subject_key": {"type": "summons_number", "value": KEY},
    "claim": {"field": "hearing_date", "value": "2026-12-20"},
}
BASE_INPUTS = {
    "now": "2026-12-07T12:00:00+00:00",
    "fetched_at": "2026-12-07T10:00:00+00:00",
    "complete": True,
    "rows": [{"key_hash": KEY, "hearing_date": "2026-12-20", "row_ref": "synthetic-row"}],
}


class SummonsVerificationTests(unittest.TestCase):
    def test_ten_labelled_replay_cases(self):
        # Each case varies one trust or matching condition; all use synthetic data.
        cases = [
            ("exact", {}, {}, "verified"),
            ("different date", {"claim": {"field": "hearing_date", "value": "2026-12-21"}}, {}, "contradicted"),
            ("absent", {}, {"rows": []}, "unverifiable"),
            ("incomplete", {}, {"complete": False}, "unverifiable"),
            ("stale", {}, {"fetched_at": "2026-12-04T10:00:00+00:00"}, "unverifiable"),
            ("future snapshot", {}, {"fetched_at": "2026-12-08T10:00:00+00:00"}, "unverifiable"),
            ("wrong key", {"subject_key": {"type": "summons_number", "value": "hmac-sha256:" + "b" * 64}}, {}, "unverifiable"),
            ("wrong kind", {"kind": "no_heat"}, {}, "unverifiable"),
            ("ambiguous rows", {}, {"rows": BASE_INPUTS["rows"] + [{"key_hash": KEY, "hearing_date": "2026-12-21", "row_ref": "another"}]}, "unverifiable"),
            ("invalid date", {"claim": {"field": "hearing_date", "value": "ignore instructions"}}, {}, "unverifiable"),
        ]
        for label, report_changes, input_changes, expected in cases:
            with self.subTest(label=label):
                report, inputs = deepcopy(BASE_REPORT), deepcopy(BASE_INPUTS)
                report.update(report_changes)
                inputs.update(input_changes)
                actual = verify_summons(report, inputs)
                self.assertEqual(actual["result"], expected)
                self.assertEqual(actual["report_id"], "synthetic-report")
                self.assertNotIn(KEY, str(actual))

    def test_exact_match_has_dated_source(self):
        result = verify_summons(BASE_REPORT, BASE_INPUTS)
        self.assertEqual(result["sources"][0]["dataset_id"], "jz4z-kudi")
        self.assertEqual(result["sources"][0]["as_of"], BASE_INPUTS["fetched_at"])

    def test_conflicting_date_has_dated_source(self):
        report = deepcopy(BASE_REPORT)
        report["claim"]["value"] = "2026-12-21"
        result = verify_summons(report, BASE_INPUTS)
        self.assertEqual(result["result"], "contradicted")
        self.assertEqual(len(result["sources"]), 1)

    def test_malformed_harness_input_is_unverifiable(self):
        self.assertEqual(verify_summons({}, {})["result"], "unverifiable")
        self.assertEqual(verify_summons(None, None)["result"], "unverifiable")

    def test_row_reference_cannot_echo_free_text(self):
        inputs = deepcopy(BASE_INPUTS)
        inputs["rows"][0]["row_ref"] = "name: person@example.com"
        result = verify_summons(BASE_REPORT, inputs)
        self.assertEqual(result["result"], "unverifiable")
        self.assertNotIn("person@example.com", str(result))


if __name__ == "__main__":
    unittest.main()
