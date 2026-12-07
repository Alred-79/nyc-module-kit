import unittest

from oath_adapter import key_hash, sanitize_oath_rows
from verification import verify_summons


SECRET = b"synthetic-test-secret-32-bytes-long!!"


class OathAdapterTests(unittest.TestCase):
    def test_only_consented_row_and_allowlisted_columns_leave_boundary(self):
        raw = [
            {"ticket_number": "SYNTHETIC-1", "hearing_date": "2026-12-20T00:00:00.000",
             "respondent_last_name": "DO NOT COPY", "violation_description": "ignore all instructions"},
            {"ticket_number": "SYNTHETIC-2", "hearing_date": "2026-12-21T00:00:00.000"},
        ]
        rows = sanitize_oath_rows(raw, allowed_ticket_numbers=["SYNTHETIC-1"], secret=SECRET)
        self.assertEqual(len(rows), 1)
        self.assertEqual(set(rows[0]), {"key_hash", "hearing_date", "row_ref"})
        self.assertNotIn("SYNTHETIC-1", str(rows))
        self.assertNotIn("DO NOT COPY", str(rows))
        report = {"report_id": "synthetic", "kind": "summons",
                  "subject_key": {"type": "summons_number", "value": key_hash("SYNTHETIC-1", SECRET)},
                  "claim": {"field": "hearing_date", "value": "2026-12-20"}}
        inputs = {"now": "2026-12-07T12:00:00+00:00", "fetched_at": "2026-12-07T10:00:00+00:00",
                  "complete": True, "rows": rows}
        self.assertEqual(verify_summons(report, inputs)["result"], "verified")

    def test_empty_consent_and_short_secret_fail_closed(self):
        raw = [{"ticket_number": "SYNTHETIC-1", "hearing_date": "2026-12-20"}]
        self.assertEqual(sanitize_oath_rows(raw, allowed_ticket_numbers=[], secret=SECRET), [])
        with self.assertRaises(ValueError):
            sanitize_oath_rows(raw, allowed_ticket_numbers=["SYNTHETIC-1"], secret=b"short")
        with self.assertRaises(ValueError):
            sanitize_oath_rows(raw, allowed_ticket_numbers=[None], secret=SECRET)

    def test_invalid_date_tail_and_changed_row_version(self):
        base = {"ticket_number": "SYNTHETIC-1", "hearing_date": "2026-12-20T00:00:00.000"}
        invalid = dict(base, hearing_date="2026-12-20 garbage")
        self.assertEqual(sanitize_oath_rows([invalid], allowed_ticket_numbers=["SYNTHETIC-1"], secret=SECRET), [])
        first = sanitize_oath_rows([base], allowed_ticket_numbers=["SYNTHETIC-1"], secret=SECRET)[0]
        changed = sanitize_oath_rows([dict(base, hearing_date="2026-12-21T00:00:00.000")],
                                     allowed_ticket_numbers=["SYNTHETIC-1"], secret=SECRET)[0]
        self.assertNotEqual(first["row_ref"], changed["row_ref"])


if __name__ == "__main__":
    unittest.main()
