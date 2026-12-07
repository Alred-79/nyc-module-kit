"""Dependency-free tests for navigation geometry, chain detection and detour logic."""
import unittest

from navigation import chains, detour, geo

FLATIRON = (40.7411, -73.9897)
UNION_SQ = (40.7359, -73.9911)
MADISON_SQ = (40.7420, -73.9876)


class Geo(unittest.TestCase):
    def test_polyline_round_trip(self):
        path = [(40.7411, -73.9897), (40.7385, -73.9905), (40.7359, -73.9911)]
        decoded = geo.decode_polyline(geo.encode_polyline(path))
        for (a, b), (c, d) in zip(path, decoded):
            self.assertAlmostEqual(a, c, places=5)
            self.assertAlmostEqual(b, d, places=5)

    def test_decodes_google_reference_polyline(self):
        # Example from Google's polyline algorithm documentation.
        pts = geo.decode_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@")
        self.assertEqual(pts, [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)])

    def test_haversine_one_block(self):
        self.assertAlmostEqual(geo.haversine_m(FLATIRON, UNION_SQ), 590, delta=20)

    def test_distance_to_path(self):
        path = [FLATIRON, UNION_SQ]
        self.assertLess(geo.distance_to_path_m((40.7385, -73.9904), path), 10)
        self.assertGreater(geo.distance_to_path_m((40.7385, -73.9800), path), 800)

    def test_remaining_path_starts_near_current(self):
        path = [FLATIRON, (40.7385, -73.9904), UNION_SQ]
        rest = geo.remaining_path(path, (40.7386, -73.9903))
        self.assertEqual(rest[-1], UNION_SQ)
        self.assertLess(geo.haversine_m(rest[0], (40.7386, -73.9903)), 15)
        self.assertNotIn(FLATIRON, rest)  # the part already walked is gone

    def test_sample_path_spacing(self):
        samples = geo.sample_path([FLATIRON, UNION_SQ], 200)
        self.assertEqual(samples[0], FLATIRON)
        self.assertEqual(samples[-1], UNION_SQ)
        self.assertEqual(len(samples), 4)  # 0, 200, 400 m and the end (~590 m)

    def test_nyc_bounds(self):
        self.assertTrue(geo.in_nyc(FLATIRON))
        self.assertFalse(geo.in_nyc((42.3601, -71.0589)))  # Boston


class Chains(unittest.TestCase):
    def test_store_numbers_and_suffixes(self):
        self.assertTrue(chains.is_known_chain("STARBUCKS COFFEE #12345"))
        self.assertTrue(chains.is_known_chain("Dunkin' Donuts"))
        self.assertTrue(chains.is_known_chain("McDonald's"))

    def test_prefix_needs_whole_words(self):
        self.assertFalse(chains.is_known_chain("Subwaystation Deli"))
        self.assertFalse(chains.is_known_chain("Sim Thai Kitchen"))
        self.assertFalse(chains.is_known_chain(""))

    def test_everyday_word_chains_need_the_name_alone_or_store_words(self):
        for name in ("Subway Inn", "Target Practice Bar", "Fresh Kitchen", "Cava Wine Bar", "Gap Year Cafe",
                     "Burlington Bakery", "Dig Bar", "H Mart"):
            with self.subTest(name):
                self.assertFalse(chains.is_known_chain(name))
        for name in ("SUBWAY", "Subway Restaurants", "SUBWAY #41231", "Target", "The Gap", "Gap Kids", "CAVA",
                     "Fresh&Co", "Dig Inn", "H&M", "Zara"):
            with self.subTest(name):
                self.assertTrue(chains.is_known_chain(name))

    def test_distinctive_chains_still_match_with_any_words_after(self):
        for name in ("Starbucks Reserve Roastery", "Chipotle Mexican Grill", "Shake Shack Madison Square Park",
                     "Dunkin' Donuts", "McDonald's #1234", "Joe & The Juice Flatiron", "Pret A Manger"):
            with self.subTest(name):
                self.assertTrue(chains.is_known_chain(name))

    def test_custom_list(self):
        self.assertTrue(chains.is_known_chain("Joe's Pizza", chains=["joe's pizza"]))
        self.assertFalse(chains.is_known_chain("Starbucks", chains=["joe's pizza"]))


def cand(pid, lat, lng, **extra):
    return {"place_id": pid, "name": pid, "lat": lat, "lng": lng, **extra}


class Detour(unittest.TestCase):
    def test_valid_detour(self):
        self.assertEqual(detour.calculate_detour(600, 300, 480), 180)

    def test_exceeds_limit(self):
        self.assertGreater(detour.calculate_detour(600, 400, 600), 300)

    def test_never_negative(self):
        self.assertEqual(detour.calculate_detour(600, 290, 300), 0)

    def test_limit_enforced_and_unroutable_dropped(self):
        cands = [cand("near", 0, 0), cand("far", 0, 0), cand("noroute", 0, 0), cand("exact", 0, 0)]
        legs = {"near": (300, 400), "far": (500, 500), "noroute": (None, 300), "exact": (400, 500)}
        kept = detour.apply_detours(cands, 600, legs, 300)
        self.assertEqual([(c["place_id"], c["detour_seconds"]) for c in kept], [("near", 100), ("exact", 300)])

    def test_shortlist_drops_far_and_caps_size(self):
        near = [cand(f"n{i}", 40.7385, -73.9904) for i in range(10)]
        far = cand("far", 40.7600, -73.9500)
        out = detour.shortlist([far, *near], FLATIRON, UNION_SQ, 300, size=8)
        self.assertEqual(len(out), 8)
        self.assertNotIn(far, out)

    def test_grade_minimum(self):
        self.assertTrue(detour.grade_meets("A", "B"))
        self.assertFalse(detour.grade_meets("C", "B"))
        self.assertFalse(detour.grade_meets(None, "A"))
        self.assertTrue(detour.grade_meets(None, None))

    def test_rank_chains_last_then_detour_then_rating(self):
        cs = [
            {"place_id": "chain", "detour_seconds": 30, "is_known_chain": True, "rating": 4.9},
            {"place_id": "slow", "detour_seconds": 280, "is_known_chain": False, "rating": 4.9},
            {"place_id": "ok", "detour_seconds": 60, "is_known_chain": False, "rating": 4.1},
            {"place_id": "best", "detour_seconds": 100, "is_known_chain": False, "rating": 4.7},
            {"place_id": "norating", "detour_seconds": 20, "is_known_chain": False},
        ]
        self.assertEqual([c["place_id"] for c in detour.rank(cs, limit=5)],
                         ["best", "ok", "norating", "slow", "chain"])


if __name__ == "__main__":
    unittest.main()
