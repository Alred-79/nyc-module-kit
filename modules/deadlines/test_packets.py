import unittest

from packets import OATH_CASES, packet_lines


class PacketTests(unittest.TestCase):
    def test_hearing_checklist_contains_only_cited_date_and_fixed_steps(self):
        facts = [{"kind": "hearing_date", "value": "2026-12-20", "source_url": OATH_CASES,
                  "as_of": "2026-12-07T10:00:00+00:00", "respondent_last_name": "PRIVATE"}]
        lines = packet_lines("hearing_checklist", facts)
        self.assertIn("Hearing date: 2026-12-20", lines)
        self.assertNotIn("PRIVATE", " ".join(lines))
        self.assertTrue(any("Official guidance:" in line for line in lines))

    def test_heat_log_requires_consent_marker_and_bounded_reading(self):
        fact = {"kind": "temperature_f", "value": 62.5, "source_url": "user:consented-reading",
                "as_of": "2026-12-07T10:00:00+00:00"}
        self.assertIn("Indoor temperature: 62.5 F", packet_lines("heat_log", [fact]))
        fact["source_url"] = "http://example.com"
        with self.assertRaises(ValueError):
            packet_lines("heat_log", [fact])

    def test_missing_citation_and_arbitrary_text_refused(self):
        with self.assertRaises(ValueError):
            packet_lines("hearing_checklist", [{"kind": "hearing_date", "value": "2026-12-20"}])
        with self.assertRaises(ValueError):
            packet_lines("heat_log", [{"kind": "note", "value": "person's name",
                                       "source_url": "user:consented-reading",
                                       "as_of": "2026-12-07T10:00:00+00:00"}])


if __name__ == "__main__":
    unittest.main()
