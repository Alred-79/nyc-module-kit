"""OpenStreetMap walking routes, on saved answers: no network."""
import copy
import json
import os
import unittest
from unittest.mock import patch

from backend.trip_tools import verified_instruction
from navigation import geo, osrm, search
from navigation.http import HttpError
from navigation.routing import RoutingError
from navigation.tools import NavigationTools

START, END, STOP = search.DEMO_START, search.DEMO_END, (40.736431, -73.990831)
with open(os.path.join(search.FIXTURES, "osrm_union_sq_madison_sq.json"), encoding="utf-8") as f:
    SAMPLE = json.load(f)


class FakeHttp:
    def __init__(self, *answers):
        self.answers, self.calls = list(answers), []

    def get_json(self, url, params=None, headers=None):
        self.calls.append((url, params, headers))
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


class Parse(unittest.TestCase):
    def test_route_follows_streets(self):
        r = osrm.parse_route(SAMPLE["direct"], START, END)
        path = geo.decode_polyline(r["polyline"])
        self.assertGreater(len(path), 50)
        self.assertLess(geo.haversine_m(path[0], START), 20)
        self.assertLess(geo.haversine_m(path[-1], END), 20)
        self.assertEqual((r["distance_meters"], r["duration_seconds"], r["source"]), (807, 646, "openstreetmap"))

    def test_steps_in_plain_words(self):
        r = osrm.parse_route(SAMPLE["direct"], START, END)
        self.assertEqual(r["steps"], ["Head northeast toward Union Square West / Broadway",
                                      "Continue on Union Square West / Broadway", "Continue on Broadway",
                                      "Follow the path on the map", "Arrive: your destination"])
        self.assertEqual(r["steps"], [d["instruction"] for d in r["step_details"]])
        self.assertAlmostEqual(sum(d["distance_meters"] for d in r["step_details"]), 807, delta=5)

    def test_see_reads_only_named_streets(self):
        r = osrm.parse_route(SAMPLE["direct"], START, END)
        self.assertEqual([verified_instruction(s)["street_name"] for s in r["steps"]],
                         [None, "Union Square West / Broadway", "Broadway", None, None])

    def test_stop_gets_its_own_arrival(self):
        r = osrm.parse_route(SAMPLE["with_stop"], START, END, [STOP])
        self.assertEqual(r["steps"].count("Arrive: your stop"), 1)
        self.assertEqual(r["steps"][-1], "Arrive: your destination")
        self.assertEqual(r["stops"], [{"lat": STOP[0], "lng": STOP[1]}])

    def test_wording(self):
        def step(kind, modifier=None, name="Broadway", bearing=0):
            return {"name": name, "maneuver": {"type": kind, "modifier": modifier, "bearing_after": bearing}}
        for s, text in ((step("turn", "left"), "Turn left onto Broadway"),
                        (step("end of road", "slight right"), "Turn slightly right onto Broadway"),
                        (step("new name", "slight left"), "Continue on Broadway"),
                        (step("continue", "uturn"), "Turn around on Broadway"),
                        (step("turn", "right", ""), "Turn right onto the path"),
                        (step("turn", "right", "x" * 81), "Turn right onto the path"),
                        (step("depart", bearing=350), "Head north on Broadway")):
            self.assertEqual(osrm.instruction(s), text)

    def test_bad_answers_are_routing_errors(self):
        far = copy.deepcopy(SAMPLE["direct"])
        far["waypoints"][0]["distance"] = 5000
        for answer in ({"code": "NoRoute"}, {}, None, {"code": "Ok", "waypoints": [], "routes": []}, far):
            with self.subTest(answer=str(answer)[:40]), self.assertRaises(RoutingError):
                osrm.parse_route(answer, START, END)


class Request(unittest.TestCase):
    def test_default_server_order_and_generic_user_agent(self):
        http = FakeHttp(SAMPLE["with_stop"])
        with patch.dict(os.environ, {"OSRM_BASE_URL": ""}):
            osrm.compute_route(START, END, [STOP], http=http)
        url, params, headers = http.calls[0]
        self.assertEqual(url, "https://routing.openstreetmap.de/routed-foot/route/v1/foot/"
                              "-73.991100,40.735900;-73.990831,40.736431;-73.987700,40.742000")
        self.assertEqual(params, {"steps": "true", "overview": "full", "geometries": "geojson"})
        self.assertNotIn("@", headers["User-Agent"])

    def test_own_server(self):
        http = FakeHttp(SAMPLE["direct"])
        with patch.dict(os.environ, {"OSRM_BASE_URL": "http://localhost:5000/"}):
            osrm.compute_route(START, END, http=http)
        self.assertTrue(http.calls[0][0].startswith("http://localhost:5000/route/v1/foot/"))


class InTheApp(unittest.TestCase):
    def tools(self, *answers):
        self.http = FakeHttp(*answers)
        return NavigationTools(lambda: (START, END), services=search.OsmServices(self.http), mode="osm",
                               get_position=lambda: (40.7380, -73.9900))

    def test_one_call_per_route_or_stop_change(self):
        tools = self.tools(SAMPLE["direct"], SAMPLE["with_stop"])
        self.assertEqual(tools.route_with_stops([])["source"], "openstreetmap")
        self.assertTrue(tools.find_places("coffee shop"))
        self.assertTrue(tools.discovery_candidates(["independent cafe"]))
        self.assertEqual(len(self.http.calls), 1)   # searches and location updates reuse the route
        tools.route_with_stops([STOP])
        tools.route_with_stops([])
        self.assertEqual(len(self.http.calls), 2)   # removing the stop reuses the first route

    def test_failure_falls_back_without_logging_places(self):
        for problem in (HttpError(503, "host/route/v1/foot/-73.99,40.73"), TimeoutError("slow"), {"code": "NoRoute"},
                        ValueError("not JSON")):
            with self.subTest(problem=str(problem)), self.assertLogs("navigation.search", "WARNING") as logs:
                r = self.tools(problem).route_with_stops([])
                self.assertEqual((r["source"], r["steps"]), ("simulated", list(search.DEMO_STEPS)))
                self.assertNotIn("40.73", "".join(logs.output))


if __name__ == "__main__":
    unittest.main()
