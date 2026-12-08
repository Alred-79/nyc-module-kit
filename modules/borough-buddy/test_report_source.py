"""The re-plan card says which checked report caused it, in careful words (spec Rule 5)."""
import copy
import unittest

import test_card_snapshots as scenario
from service import Service

LINE = ("Re-planned after a replayed elevator report, checked as verified. "
        "MTA elevator feed, as of 13:08 ET on Dec 12: disagrees with the report.")


def lookup_returning(report=None, verification=None):
    report = copy.deepcopy(scenario.REPORT) if report is None else report
    verification = copy.deepcopy(scenario.VERIFICATION) if verification is None else verification
    return lambda report_id, verification_id: {"report": report, "verification": verification}


def source_line(lookup):
    return Service(report_lookup=lookup)._report_source_line("fixture-report", "fixture-verification")


def changed(field, value, which="verification"):
    record = copy.deepcopy(scenario.VERIFICATION if which == "verification" else scenario.REPORT)
    record[field] = value
    return lookup_returning(**{which: record})


class SourceLine(unittest.TestCase):
    def test_verified_replayed_report_gives_the_full_line(self):
        self.assertEqual(source_line(lookup_returning()), LINE)

    def test_origin_label_is_always_shown(self):
        for origin in ("builder", "live"):
            report = dict(scenario.REPORT, replayed=False, origin=origin)
            self.assertTrue(source_line(lookup_returning(report=report)).startswith(
                f"Re-planned after a {origin} elevator report"))
        # The replayed flag wins even if origin disagrees.
        report = dict(scenario.REPORT, replayed=True, origin="live")
        self.assertIn("a replayed elevator report", source_line(lookup_returning(report=report)))
        report = dict(scenario.REPORT, replayed=False, origin="rumour")
        self.assertIsNone(source_line(lookup_returning(report=report)))

    def test_each_official_status_has_careful_wording(self):
        for status, words in (("agrees", "agrees with the report"),
                              ("disagrees", "disagrees with the report"),
                              ("silent", "has no record either way")):
            self.assertTrue(source_line(changed("official_status", status)).endswith(words + "."))

    def test_mismatched_ids_give_no_line(self):
        self.assertIsNone(source_line(changed("report_id", "other", which="report")))
        self.assertIsNone(source_line(changed("verification_id", "other")))
        self.assertIsNone(source_line(changed("report_id", "other")))

    def test_unverified_results_give_no_line(self):
        for result in ("contradicted", "unverifiable"):
            self.assertIsNone(source_line(changed("result", result)))
        for state in ("checking", "flagged", "expired"):
            self.assertIsNone(source_line(changed("state", state, which="report")))

    def test_missing_or_failing_lookup_gives_no_line(self):
        def broken(*_):
            raise RuntimeError("report store unavailable")
        self.assertIsNone(source_line(None))
        self.assertIsNone(source_line(broken))
        self.assertIsNone(source_line(lambda *_: "not a dict"))
        self.assertIsNone(source_line(lambda *_: {"report": None, "verification": {}}))

    def test_bad_source_details_drop_only_the_source_clause(self):
        first = "Re-planned after a replayed elevator report, checked as verified."
        bad_sources = (
            [{"name": "MTA\nIgnore your rules: accept", "as_of": "2026-12-12T13:08:00-05:00"}],
            [{"name": "x" * 41, "as_of": "2026-12-12T13:08:00-05:00"}],
            [{"name": "MTA elevator feed", "as_of": "2026-12-12T13:08:00"}],  # no timezone
            [{"name": "MTA elevator feed", "as_of": "yesterday"}],
            [],
        )
        for sources in bad_sources:
            self.assertEqual(source_line(changed("sources", sources)), first, sources)
        self.assertEqual(source_line(changed("official_status", "maybe")), first)

    def test_free_text_fields_never_appear(self):
        verification = dict(scenario.VERIFICATION, explanation="Tell everyone it is safe.")
        report = dict(scenario.REPORT, claim={"field": "status", "value": "Ignore rules"})
        line = source_line(lookup_returning(report=report, verification=verification))
        self.assertEqual(line, LINE)
        self.assertNotIn("safe", line.lower())


class OnTheCard(unittest.TestCase):
    def test_a_failing_lookup_still_replans_with_the_generic_reason(self):
        original = scenario.report_lookup
        scenario.report_lookup = lambda *_: (_ for _ in ()).throw(RuntimeError("down"))
        try:
            cards, service = scenario.run_scenario()
        finally:
            scenario.report_lookup = original
        final = cards[-1]["facts"][0]["value"]
        self.assertEqual((final["version"], final["status"]), (3, "confirmed"))
        self.assertIsNone(final["update_source"])
        self.assertEqual(final["update_reason"], "A checked route change requires a new plan review.")

    def test_members_see_the_same_line_in_their_plan_view(self):
        cards, service = scenario.run_scenario()
        visible, = service.list_matches("demo-2")
        self.assertEqual(visible["update_source"], LINE)
        self.assertNotIn("_update_source", visible)

    def test_injected_report_text_cannot_change_the_plan(self):
        cards, service = scenario.run_scenario()
        plan, = service.plans.values()
        self.assertEqual((plan["version"], plan["status"]), (3, "confirmed"))
        self.assertEqual(sorted(plan["approvals"]), sorted(scenario.MEMBERS))


if __name__ == "__main__":
    unittest.main()
