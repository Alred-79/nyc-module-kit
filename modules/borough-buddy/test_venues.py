import json
import unittest

from venues import DAYS, find_suitable_venues, is_open, load_venues


def group(**change):
    g = {"candidate_id": "cg_x", "member_ids": ["a", "b", "c", "d"], "activity_tags": ["books", "chess"],
         "time_slots": ["sat-afternoon"], "budget_max": 0, "meeting_area": {"lat": 40.495, "lon": -74.447}}
    g.update(change)
    return g


class Catalog(unittest.TestCase):
    def test_15_to_25_free_public_venues_in_the_test_region(self):
        venues = load_venues()
        self.assertTrue(15 <= len(venues) <= 25)
        self.assertEqual(len({v["venue_id"] for v in venues}), len(venues))
        for v in venues:
            self.assertTrue(v["free"])
            self.assertTrue(40.45 < v["lat"] < 40.52 and -74.47 < v["lon"] < -74.41, v["name"])
            self.assertEqual(set(v["open"]), {"morning", "afternoon", "evening"})

    def test_every_verified_venue_records_its_review(self):
        for v in load_venues():
            if v.get("verified") is not True:
                self.assertIsNot(v.get("opening_hours_verified"), True, v["venue_id"])
                continue
            self.assertTrue(v.get("source_url", "").startswith("https://"), v["venue_id"])
            self.assertRegex(v.get("verified_at", ""), r"^\d{4}-\d{2}-\d{2}$", v["venue_id"])
            self.assertTrue(v.get("reviewer"), v["venue_id"])
            self.assertTrue(v.get("hours_note"), v["venue_id"])
            self.assertIs(v.get("coords_checked"), True, v["venue_id"])


class Ranking(unittest.TestCase):
    def setUp(self):
        self.venues = [dict(v, verified=True, opening_hours_verified=True) for v in load_venues()]

    def test_best_first_and_explained(self):
        picks = find_suitable_venues(group(), self.venues)
        self.assertTrue(picks)
        scores = [p["score"] for p in picks]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertTrue(all(p["why"] for p in picks))
        self.assertEqual(picks[0]["kind"], "library")

    def test_only_open_venues(self):
        venues = {v["venue_id"]: v for v in self.venues}
        for p in find_suitable_venues(group(time_slots=["tue-evening"]), self.venues, limit=20):
            self.assertTrue(venues[p["venue_id"]]["open"]["evening"])

    def test_respects_walking_distance(self):
        for p in find_suitable_venues(group(), limit=20, max_km=0.5):
            self.assertLessEqual(p["distance_km"], 0.5)
        far = group(meeting_area={"lat": 40.35, "lon": -74.66})
        self.assertEqual(find_suitable_venues(far), [])

    def test_indoor_and_step_free_requests(self):
        for p in find_suitable_venues(group(), self.venues, need_indoor=True, limit=20):
            self.assertTrue(p["indoor"])
        # Only venues whose step-free access was reviewed are promised.
        picks = find_suitable_venues(group(), self.venues, need_step_free=True, limit=20)
        self.assertTrue(picks)
        venues = {v["venue_id"]: v for v in self.venues}
        for p in picks:
            self.assertIs(venues[p["venue_id"]]["step_free"], True)
        unreviewed = [dict(v, step_free=None) for v in self.venues]
        self.assertEqual(find_suitable_venues(group(), unreviewed, need_step_free=True), [])

    def test_every_accessibility_claim_has_a_source(self):
        for v in load_venues():
            claims = v.get("step_free") is True or bool(v.get("accessibility"))
            if claims:
                self.assertTrue(v.get("accessibility_source_url", "").startswith("https://"), v["venue_id"])
                self.assertRegex(v.get("accessibility_reviewed_at", ""), r"^\d{4}-\d{2}-\d{2}$", v["venue_id"])
                self.assertIs(v.get("verified"), True, v["venue_id"])
            self.assertTrue(set(v.get("accessibility", [])) <= {"low-sensory", "hearing-support", "nearby-restroom"},
                            v["venue_id"])

    def test_deterministic_and_public_only(self):
        self.assertEqual(find_suitable_venues(group(), self.venues), find_suitable_venues(group(), self.venues))
        text = json.dumps(find_suitable_venues(group(), self.venues, limit=20))
        self.assertNotIn("home", text)

    def test_unreviewed_candidates_are_never_recommended(self):
        catalog = load_venues()
        held = [v for v in catalog if v.get("verified") is not True]
        self.assertTrue(held)
        self.assertEqual(find_suitable_venues(group(), held, limit=20), [])
        reviewed = {v["venue_id"] for v in catalog if v.get("verified") is True}
        picks = find_suitable_venues(group(), limit=20)
        self.assertTrue(picks)
        self.assertTrue(all(p["venue_id"] in reviewed for p in picks))

    def test_closed_weekdays_are_never_recommended(self):
        venues = {v["venue_id"]: v for v in self.venues}
        zimmerli, library = venues["nb-zimmerli"], venues["nb-free-public-library"]
        self.assertFalse(is_open(zimmerli, "mon-afternoon"))
        self.assertFalse(is_open(zimmerli, "tue-afternoon"))
        self.assertTrue(is_open(zimmerli, "wed-afternoon"))
        self.assertFalse(is_open(library, "sun-afternoon"))
        self.assertTrue(is_open(library, "sat-afternoon"))
        art = group(activity_tags=["art"], time_slots=["mon-afternoon"])
        picks = find_suitable_venues(art, [zimmerli, library], limit=20)
        self.assertNotIn("nb-zimmerli", [p["venue_id"] for p in picks])
        sunday = find_suitable_venues(group(time_slots=["sun-afternoon"]), [library])
        self.assertEqual(sunday, [])

    def test_early_closing_slots_are_never_recommended(self):
        library = next(v for v in self.venues if v["venue_id"] == "nb-free-public-library")
        self.assertTrue(is_open(library, "thu-evening"))
        self.assertFalse(is_open(library, "fri-evening"))
        self.assertFalse(is_open(library, "sat-evening"))
        self.assertTrue(is_open(library, "sat-afternoon"))
        self.assertEqual(find_suitable_venues(group(time_slots=["fri-evening"]), [library]), [])

    def test_first_open_slot_skips_a_closed_day(self):
        zimmerli = next(v for v in self.venues if v["venue_id"] == "nb-zimmerli")
        pick, = find_suitable_venues(group(time_slots=["mon-afternoon", "thu-afternoon"]), [zimmerli])
        self.assertEqual(pick["slot"], "thu-afternoon")

    def test_closed_days_are_valid_weekday_names(self):
        for v in load_venues():
            days = v.get("closed_days", [])
            self.assertTrue(set(days) <= set(DAYS), v["venue_id"])
            self.assertEqual(len(days), len(set(days)), v["venue_id"])
            self.assertLess(len(days), 7, v["venue_id"])
            for slot in v.get("closed_slots", []):
                day, part = slot.split("-", 1)
                self.assertIn(day, DAYS, v["venue_id"])
                self.assertIn(part, v["open"], v["venue_id"])

    def test_reviewed_venue_with_unverified_hours_is_excluded(self):
        venue = dict(self.venues[0], opening_hours_verified=False)
        self.assertEqual(find_suitable_venues(group(), [venue]), [])


if __name__ == "__main__":
    unittest.main()
