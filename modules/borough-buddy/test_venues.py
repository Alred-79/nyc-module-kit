import json
import unittest

from venues import find_suitable_venues, load_venues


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
        # No venue's step-free access is checked yet, so none is promised.
        self.assertEqual(find_suitable_venues(group(), self.venues, need_step_free=True), [])

    def test_deterministic_and_public_only(self):
        self.assertEqual(find_suitable_venues(group(), self.venues), find_suitable_venues(group(), self.venues))
        text = json.dumps(find_suitable_venues(group(), self.venues, limit=20))
        self.assertNotIn("home", text)

    def test_unreviewed_candidates_are_never_recommended(self):
        self.assertEqual(find_suitable_venues(group()), [])

    def test_reviewed_venue_with_unverified_hours_is_excluded(self):
        venue = dict(self.venues[0], opening_hours_verified=False)
        self.assertEqual(find_suitable_venues(group(), [venue]), [])


if __name__ == "__main__":
    unittest.main()
