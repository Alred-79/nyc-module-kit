import unittest
from datetime import date, timedelta

from playbook import DeadlineBook, OATH_MISSED_HEARING_RULE


KEY = "hmac-sha256:" + "a" * 64
NOW = "2026-12-07T12:00:00+00:00"


def trigger(hearing_date="2026-12-20", **changes):
    value = {"key_hash": KEY, "hearing_date": hearing_date, "row_ref": "synthetic-row",
             "as_of": "2026-12-07T10:00:00+00:00"}
    value.update(changes)
    return value


class PlaybookTests(unittest.TestCase):
    def setUp(self):
        self.book = DeadlineBook()

    def run_case(self, data, dry_run=False):
        return self.book.run_playbook("oath-never-default", data, user_id="person-1",
                                      now=NOW, dry_run=dry_run)

    def test_hearing_date_has_official_source(self):
        item = self.run_case(trigger())["deadlines"][0]
        self.assertEqual(item["due_on"], "2026-12-20")
        self.assertEqual(item["source_fact"]["dataset_id"], "jz4z-kudi")
        self.assertEqual(item["status"], "upcoming")

    def test_75_day_window_table(self):
        for missed, expected in [("2026-12-01", "2027-02-14"),
                                 ("2026-11-01", "2027-01-15"),
                                 ("2024-02-29", "2024-05-14")]:
            with self.subTest(missed=missed):
                data = trigger(missed, official_status="default", prior_reopen_request=False,
                               missed_hearing_date=missed)
                result = self.run_case(data)
                reopen = result["deadlines"][1]
                self.assertEqual(reopen["due_on"], expected)
                self.assertEqual(reopen["cite"], OATH_MISSED_HEARING_RULE)
                self.assertEqual(reopen["confidence"], "possible")
                self.assertEqual(date.fromisoformat(reopen["due_on"]) - date.fromisoformat(missed), timedelta(days=75))

    def test_no_window_without_confirmed_default_and_no_prior_request(self):
        for status, prior in [(None, False), ("default", True), ("default", None)]:
            with self.subTest(status=status, prior=prior):
                result = self.run_case(trigger("2026-12-01", official_status=status,
                                               prior_reopen_request=prior, missed_hearing_date="2026-12-01"))
                self.assertEqual(len(result["deadlines"]), 1)

    def test_future_missed_date_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "past or current"):
            self.run_case(trigger("2026-12-20", official_status="default",
                                  prior_reopen_request=False, missed_hearing_date="2026-12-20"))

    def test_later_status_change_retires_old_reopening_window(self):
        initial = trigger("2026-12-07", official_status="default",
                          prior_reopen_request=False, missed_hearing_date="2026-12-07")
        self.run_case(initial)
        self.assertEqual(len(self.book.deadlines_for("person-1", now=NOW)), 2)
        updated = trigger("2026-12-07", official_status="hearing_held",
                          prior_reopen_request=False, missed_hearing_date="2026-12-07")
        self.run_case(updated)
        items = self.book.deadlines_for("person-1", now=NOW)
        self.assertEqual([item["kind"] for item in items], ["oath_hearing"])
        self.assertEqual([item["kind"] for item in self.book.due_events(now=NOW, lead_days=90)],
                         ["oath_hearing"])

    def test_prior_reopen_request_retires_old_window(self):
        self.run_case(trigger("2026-12-07", official_status="default",
                              prior_reopen_request=False, missed_hearing_date="2026-12-07"))
        self.run_case(trigger("2026-12-07", official_status="default",
                              prior_reopen_request=True, missed_hearing_date="2026-12-07"))
        self.assertEqual([item["kind"] for item in self.book.deadlines_for("person-1", now=NOW)],
                         ["oath_hearing"])

    def test_dry_run_does_not_retire_existing_window(self):
        self.run_case(trigger("2026-12-07", official_status="default",
                              prior_reopen_request=False, missed_hearing_date="2026-12-07"))
        self.run_case(trigger("2026-12-07", official_status="hearing_held",
                              prior_reopen_request=False, missed_hearing_date="2026-12-07"), dry_run=True)
        self.assertEqual([item["kind"] for item in self.book.deadlines_for("person-1", now=NOW)],
                         ["oath_hearing", "oath_reopen_request"])

    def test_older_fresh_snapshot_cannot_retire_newer_default(self):
        self.run_case(trigger("2026-12-07", official_status="default",
                              prior_reopen_request=False, missed_hearing_date="2026-12-07"))
        stale = trigger("2026-12-07", official_status="hearing_held",
                        prior_reopen_request=False, missed_hearing_date="2026-12-07",
                        as_of="2026-12-07T09:00:00+00:00")
        with self.assertRaisesRegex(ValueError, "older OATH evidence"):
            self.run_case(stale)
        self.assertEqual([item["kind"] for item in self.book.deadlines_for("person-1", now=NOW)],
                         ["oath_hearing", "oath_reopen_request"])

    def test_dry_run_and_user_filter(self):
        self.run_case(trigger(), dry_run=True)
        self.assertEqual(self.book.deadlines_for("person-1", now=NOW), [])
        self.run_case(trigger())
        self.assertEqual(len(self.book.deadlines_for("person-1", now=NOW)), 1)
        self.assertEqual(self.book.deadlines_for("person-2", now=NOW), [])

    def test_stale_or_unsafe_source_refused(self):
        for data in [trigger(as_of="2026-12-01T10:00:00+00:00"),
                     trigger(row_ref="name: Jane Doe"), trigger(key_hash="raw-number")]:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    self.run_case(data)

    def test_due_events_are_deduplicated_and_date_bounded(self):
        self.run_case(trigger("2026-12-10"))
        self.run_case(trigger("2026-12-20", key_hash="hmac-sha256:" + "b" * 64))
        first = self.book.due_events(now=NOW, lead_days=7)
        self.assertEqual([item["due_on"] for item in first], ["2026-12-10"])
        self.assertEqual(self.book.due_events(now=NOW, lead_days=7), first)
        self.assertTrue(self.book.ack_due(first[0]["deadline_id"]))
        self.assertEqual(self.book.due_events(now=NOW, lead_days=7), [])
        later = self.book.due_events(now="2026-12-15T12:00:00+00:00", lead_days=7)
        self.assertEqual([item["due_on"] for item in later], ["2026-12-20"])


if __name__ == "__main__":
    unittest.main()
