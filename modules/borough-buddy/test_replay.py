import unittest

from replay import render_html, replay


class RouteReplay(unittest.TestCase):
    def test_versions_venue_and_member_statuses(self):
        original, changed, pending, final = replay()
        self.assertEqual([(s["version"], s["state"]) for s in (original, changed, pending, final)],
                         [(2, "confirmed"), (3, "changed"), (3, "changed"), (3, "confirmed")])
        self.assertNotEqual(original["venue"], changed["venue"])
        self.assertEqual(changed["end"], "2026-12-12T15:31:00-05:00")
        self.assertEqual({status for _, status in changed["members"]}, {"waiting"})
        self.assertEqual([status for _, status in pending["members"]].count("accepted"), 3)
        self.assertEqual({status for _, status in final["members"]}, {"accepted"})
        self.assertIsNone(original["source"])
        self.assertIn("replayed elevator report", changed["source"])
        self.assertIn("MTA elevator feed, as of 13:08 ET on Dec 12", changed["source"])

    def test_card_escapes_text_and_excludes_private_fields(self):
        stages = replay()
        stages[0]["venue"] = "<script>untrusted</script>"
        html = render_html(stages)
        self.assertIn("&lt;script&gt;untrusted&lt;/script&gt;", html)
        self.assertNotIn("<script>", html)
        for private in ("demo-1", "40.495", "availability", "budget_max", "fixture-report"):
            self.assertNotIn(private, html)
