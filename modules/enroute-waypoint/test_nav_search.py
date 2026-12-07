"""Dependency-free tests for the route-aware search pipeline and the agent tools (no keys)."""
import unittest

from navigation import geo, municipal, search
from navigation.http import HttpError
from navigation.tools import NavigationTools

FLATIRON, UNION_SQ = (40.7411, -73.9897), (40.7359, -73.9911)


class FakeServices:
    """Google-like places and fixed walking legs, so detour maths is exact."""

    def __init__(self, places, records=(), legs=None, direct=600, dohmh_error=False, near=()):
        self._places, self._records, self._near = places, list(records), list(near)
        self.near_calls = []
        self._legs, self._direct, self._dohmh_error = legs or {}, direct, dohmh_error
        self.leg_calls = []

    def route(self, origin, destination, stops=()):
        return {"polyline": geo.encode_polyline([origin, *stops, destination]), "duration_seconds": 610,
                "distance_meters": 700, "steps": ["Head south on Broadway"], "step_details": [],
                "source": "google-routes", "stops": [{"lat": s[0], "lng": s[1]} for s in stops]}

    def places(self, text, polyline):
        return list(self._places)

    def dohmh_corridor(self, path, cuisine):
        if self._dohmh_error:
            raise HttpError(503, "down")
        return list(self._records)

    def dohmh_near(self, points):
        self.near_calls.append(points)
        return list(self._near)

    def legs(self, origin, destination, stops):
        self.leg_calls.append(stops)
        by_point = {(p["lat"], p["lng"]): self._legs.get(p["place_id"], (None, None)) for p in self._places}
        for r in self._records:
            by_point.setdefault((r["lat"], r["lng"]), self._legs.get("dohmh:" + r["camis"], (None, None)))
        return self._direct, [by_point.get(s, (None, None)) for s in stops]


def gplace(pid, name, lat=40.7390, lng=-73.9900, rating=4.5):
    return {"place_id": pid, "name": name, "lat": lat, "lng": lng, "rating": rating, "user_rating_count": 100,
            "open_now": True, "primary_type": "restaurant", "address": "x", "source": "google-places"}


def record(camis, name, grade="A", lat=40.7390, lng=-73.9900, cuisine="Thai"):
    return {"camis": camis, "name": name, "lat": lat, "lng": lng, "cuisine": cuisine, "address": "y",
            "inspection_grade": grade, "inspection_date": "2026-09-14" if grade else None,
            "last_inspection_date": "2026-09-14", "inspection_status": "graded" if grade else "no_letter_grade",
            "source": "NYC DOHMH Restaurant Inspection Results (43nn-pn8j)", "fetched_at": "2026-12-06"}


def run(services, mode="nyc", **kw):
    return search.find_along_route(FLATIRON, UNION_SQ, [{"query": "restaurant", "cuisine": kw.pop("cuisine", "thai")}],
                                   services=services, mode=mode, **kw)


class Mode(unittest.TestCase):
    def test_auto_mode(self):
        self.assertEqual(search.choose_mode(FLATIRON, UNION_SQ, {}), "osm")
        key = {"GOOGLE_MAPS_API_KEY": "k"}
        self.assertEqual(search.choose_mode(FLATIRON, UNION_SQ, key), "nyc")
        self.assertEqual(search.choose_mode((42.36, -71.06), (42.35, -71.05), key), "local")
        self.assertEqual(search.choose_mode(FLATIRON, UNION_SQ, {**key, "NAV_MODE": "offline"}), "offline")

    def test_text_query(self):
        self.assertEqual(search.text_query("restaurant", "thai"), "thai restaurant")
        self.assertEqual(search.text_query("thai restaurant", "Thai"), "Thai restaurant")
        self.assertEqual(search.text_query(None, None, "local bookstore"), "local bookstore")


class Pipeline(unittest.TestCase):
    def test_detour_limit_enforced_and_three_max(self):
        ps = [gplace(f"p{i}", f"Place {i}", lng=-73.9900 + i * 1e-4) for i in range(6)]
        legs = {"p0": (300, 400), "p1": (300, 350), "p2": (500, 500), "p3": (320, 300), "p4": (310, 310),
                "p5": (None, 200)}
        out = run(FakeServices(ps, legs=legs))["candidates"]
        self.assertEqual(len(out), 3)
        self.assertTrue(all(c["detour_seconds"] <= 300 for c in out))
        self.assertNotIn("p2", [c["place_id"] for c in out])
        self.assertNotIn("p5", [c["place_id"] for c in out])

    def test_chains_excluded_or_ranked_last(self):
        ps = [gplace("chain", "Starbucks"), gplace("indie", "Lucky Thai", lng=-73.9901)]
        legs = {"chain": (300, 310), "indie": (300, 400)}
        self.assertEqual([c["place_id"] for c in run(FakeServices(ps, legs=legs))["candidates"]], ["indie"])
        both = run(FakeServices(ps, legs=legs), exclude_chains=False)["candidates"]
        self.assertEqual([c["place_id"] for c in both], ["indie", "chain"])
        self.assertTrue(both[1]["is_known_chain"])

    def test_google_place_enriched_with_matching_record(self):
        svc = FakeServices([gplace("g1", "Lucky Thai")], [record("9", "Lucky Thai Kitchen")],
                           legs={"g1": (300, 400)})
        [c] = run(svc)["candidates"]
        self.assertEqual((c["inspection_grade"], c["inspection_date"]), ("A", "2026-09-14"))
        self.assertEqual(c["source"], "nyc-dohmh+google-places")
        self.assertIn("43nn-pn8j", c["municipal_source"])
        self.assertEqual(c["rating"], 4.5)

    def test_unmatched_record_added_without_rating(self):
        svc = FakeServices([], [record("9", "Quiet Thai", lng=-73.9902)], legs={"dohmh:9": (300, 350)})
        [c] = run(svc)["candidates"]
        self.assertEqual((c["place_id"], c["rating"], c["source"]), ("dohmh:9", None, "nyc-dohmh"))

    def test_min_grade_drops_unknown_and_lower(self):
        svc = FakeServices([gplace("g1", "No Record Thai", lng=-73.9905)],
                           [record("1", "Grade B Thai", "B", lng=-73.9895), record("2", "Grade A Thai", "A")],
                           legs={"g1": (300, 300), "dohmh:1": (300, 300), "dohmh:2": (300, 350)})
        result = run(svc, min_inspection_grade="A")
        self.assertEqual([c["place_id"] for c in result["candidates"]], ["dohmh:2"])
        self.assertTrue(result["notes"])

    def test_missing_vs_unavailable_vs_not_applicable(self):
        legs = {"g1": (300, 300)}
        [c] = run(FakeServices([gplace("g1", "Lucky Thai")], [], legs=legs))["candidates"]
        self.assertEqual((c["municipal_data_available"], c["inspection_status"]), (False, "no_record"))
        res = run(FakeServices([gplace("g1", "Lucky Thai")], dohmh_error=True, legs=legs))
        self.assertEqual(res["candidates"][0]["inspection_status"], "unavailable")
        self.assertTrue(res["notes"])
        [c] = run(FakeServices([gplace("g1", "Lucky Thai")], legs=legs), mode="local")["candidates"]
        self.assertEqual((c["inspection_status"], c["source"]), ("not_applicable", "google-places"))

    def test_off_corridor_record_found_before_saying_no_record(self):
        villa = record("5", "Thai Villa", "A", lat=40.7390, lng=-73.9901, cuisine="Asian/Asian Fusion")
        pizza = record("6", "Pizza Next Door", "B", lat=40.7390, lng=-73.9902, cuisine="Pizza")
        svc = FakeServices([gplace("g1", "Thai Villa")], [], legs={"g1": (300, 300)}, near=[villa, pizza])
        out = run(svc)["candidates"]
        self.assertEqual(len(svc.near_calls), 1)
        self.assertEqual([c["place_id"] for c in out], ["g1"])   # the pizza place is not added
        self.assertEqual((out[0]["inspection_status"], out[0]["inspection_grade"]), ("graded", "A"))

    def test_plain_restaurant_prefers_places_over_unrated_records(self):
        legs = {"g1": (300, 300), "dohmh:9": (300, 300)}
        other = record("9", "Quiet Thai", lng=-73.9902)
        out = run(FakeServices([gplace("g1", "Rated Bistro")], [other], legs=legs), cuisine=None)["candidates"]
        self.assertEqual([c["place_id"] for c in out], ["g1"])
        out = run(FakeServices([], [other], legs=legs), cuisine=None)["candidates"]
        self.assertEqual([c["place_id"] for c in out], ["dohmh:9"])

    def test_no_near_lookup_when_everything_matched(self):
        svc = FakeServices([gplace("g1", "Lucky Thai")], [record("9", "Lucky Thai")], legs={"g1": (300, 300)})
        run(svc)
        self.assertEqual(svc.near_calls, [])

    def test_routing_cost_bounded(self):
        ps = [gplace(f"p{i}", f"Place {i}", lng=-73.9900 + i * 1e-5) for i in range(20)]
        svc = FakeServices(ps, legs={p["place_id"]: (300, 300) for p in ps})
        run(svc)
        self.assertEqual(len(svc.leg_calls), 1)
        self.assertLessEqual(len(svc.leg_calls[0]), 8)


class Offline(unittest.TestCase):
    """End to end on the saved DOHMH snapshot, no keys and no network."""

    def tools(self):
        return NavigationTools(lambda: (FLATIRON, UNION_SQ), services=search.OfflineServices(), mode="offline",
                               get_position=lambda: (40.7390, -73.9900))

    def test_ask_thai_with_grade(self):
        out = self.tools().find_places("restaurant", cuisine="thai", max_detour_seconds=300,
                                       min_inspection_grade="A")
        self.assertTrue(out)
        self.assertLessEqual(len(out), 3)
        for c in out:
            self.assertEqual(c["source"], "simulated")
            self.assertEqual(c["inspection_grade"], "A")
            self.assertLessEqual(c["detour_seconds"], 300)
            self.assertEqual(c["cuisine"], "Thai")

    def test_everyday_phrases_find_the_right_places(self):
        for query, cuisines in (("coffee shop", {"Coffee/Tea"}), ("local coffee shop", {"Coffee/Tea"}),
                                ("pizza place", {"Pizza"}), ("italian restaurant", {"Italian"}),
                                ("restaurant", set(municipal.RESTAURANT_CUISINES))):
            with self.subTest(query):
                out = self.tools().find_places(query)
                self.assertTrue(out)
                self.assertLessEqual({c["cuisine"] for c in out}, cuisines)

    def test_local_bookstore_still_finds_bookstores(self):
        out = self.tools().find_places("local bookstore")
        self.assertTrue(out)
        self.assertTrue(all("Book" in c["name"] or "Chapter" in c["name"] for c in out))

    def test_contract_fields_for_backend(self):
        c = self.tools().find_places("cafe", cuisine="coffee")[0]
        for field in ("place_id", "name", "lat", "lng", "detour_seconds", "is_known_chain",
                      "municipal_data_available", "inspection_grade", "inspection_date", "source", "category"):
            self.assertIn(field, c)

    def test_discover_returns_categories_and_skips_chains(self):
        out = self.tools().discovery_candidates(["local bookstore", "used bookstore"])
        self.assertTrue(out)
        self.assertLessEqual(len(out), 5)
        self.assertTrue(all(c["category"] in ("local bookstore", "used bookstore") for c in out))
        self.assertNotIn("Barnes & Noble", [c["name"] for c in out])

    def test_discover_food_category_uses_inspection_data(self):
        out = self.tools().discovery_candidates(["independent cafe"])
        self.assertTrue(out)
        self.assertTrue(all(c["cuisine"] == "Coffee/Tea" and c["category"] == "independent cafe" for c in out))

    def test_only_the_demo_walk_has_steps_and_they_say_demo(self):
        offline = search.OfflineServices()
        demo = offline.route(search.DEMO_START, search.DEMO_END)
        self.assertEqual(demo["steps"], [d["instruction"] for d in demo["step_details"]])
        self.assertTrue(all("demo directions" in s for s in demo["steps"]))
        self.assertEqual(demo["source"], "simulated")
        for ends in ((search.DEMO_END, search.DEMO_START), (FLATIRON, UNION_SQ), (search.DEMO_START, (40.7265, -73.9818))):
            other = offline.route(*ends)
            self.assertEqual(other["step_details"], [])
            self.assertIn("no real directions", other["steps"][0])

    def test_route_and_stop_keep_destination(self):
        tools = self.tools()
        r = tools.get_route(*FLATIRON, *UNION_SQ)
        self.assertEqual(r["source"], "simulated")
        stop = (40.7390, -73.9900)
        new = tools.route_with_stops([stop])
        self.assertEqual(new["destination"], {"lat": UNION_SQ[0], "lng": UNION_SQ[1]})
        self.assertEqual(new["stops"], [{"lat": stop[0], "lng": stop[1]}])
        self.assertGreaterEqual(new["duration_seconds"], r["duration_seconds"])

    def test_stops_ordered_along_route(self):
        tools = self.tools()
        later, sooner = (40.7365, -73.9909), (40.7405, -73.9899)
        new = tools.route_with_stops([later, sooner])
        self.assertEqual([(s["lat"], s["lng"]) for s in new["stops"]], [sooner, later])

    def test_no_route_means_no_results(self):
        self.assertEqual(NavigationTools(lambda: None, mode="offline").find_places("thai"), [])

    def test_bad_inputs_clamped(self):
        out = self.tools().find_places("restaurant", cuisine="thai", max_detour_seconds=99999,
                                       min_inspection_grade="Z")
        self.assertTrue(all(c["detour_seconds"] <= 1800 for c in out))


class DiscoverContract(unittest.TestCase):
    def test_output_passes_person3_filter(self):
        from intelligence.candidates import pick_suggestions
        tools = NavigationTools(lambda: (FLATIRON, UNION_SQ), services=search.OfflineServices(), mode="offline",
                                get_position=lambda: (40.7400, -73.9899))
        found = tools.discovery_candidates(["local bookstore"])
        self.assertEqual(len(pick_suggestions(found)), 1)


class Failures(unittest.TestCase):
    def test_network_failure_returns_empty_and_records_error(self):
        class Down(FakeServices):
            def route(self, *a, **k):
                raise HttpError(503, "down")
        tools = NavigationTools(lambda: (FLATIRON, UNION_SQ), services=Down([]), mode="nyc")
        with self.assertLogs("navigation.tools", "WARNING"):
            self.assertEqual(tools.find_places("thai"), [])
            self.assertIn("503", tools.last_error)
            self.assertEqual(tools.get_route(*FLATIRON, *UNION_SQ)["error"], "walking route unavailable")


if __name__ == "__main__":
    unittest.main()
