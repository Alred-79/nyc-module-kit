"""Backend wired to the real navigation/ and intelligence/ code, in offline mode: no keys, no network."""
import base64
import json
import os
import unittest
from unittest.mock import Mock, patch

from backend import agent, main
from backend.schemas import LatLng, Preferences
from backend.state import TripStore
from backend.trip_tools import SEARCH_UNAVAILABLE, TripTools, discover_categories, verified_instruction
from intelligence.demo_walk import SAMPLE_PNG
from navigation import search
from navigation.routing import RoutingError

START, END = LatLng(40.742, -73.9877), LatLng(40.7359, -73.9911)  # Madison Sq Park to Union Sq
OFFLINE = {"NAV_MODE": "offline"}


def walk(fraction):
    return LatLng(START.lat + (END.lat - START.lat) * fraction, START.lng + (END.lng - START.lng) * fraction)


def vision_reply(sign):
    return json.dumps({"street_signs": [sign], "landmarks": [], "businesses": [], "image_quality": "clear"})


class Offline(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, OFFLINE)
        env.start()
        self.addCleanup(env.stop)
        self.clock = [0]
        self.store = TripStore()
        self.trip = self.store.get_or_create()
        self.infer, self.model = Mock(return_value=["gallery"]), Mock(return_value=vision_reply("E 23rd St"))
        self.tools = TripTools(self.trip, self.store, infer_categories=self.infer, call_model=self.model,
                               now=lambda: self.clock[0])
        self.tools.plan(START, END)
        self.agent_tools = {t.__name__: t for t in self.tools.agent_tools()}


class Navigation(Offline):
    def test_planned_route_has_geometry_and_steps(self):
        self.assertTrue(self.trip.route.polyline and self.trip.route.steps and self.trip.route.duration_seconds)

    def test_agent_gets_real_tools_with_docstrings(self):
        self.assertEqual(set(self.agent_tools), {"get_route", "find_places", "get_municipal_data",
                                                 "find_similar_places", "analyze_photo", "propose_stop",
                                                 "elevator_status", "verify_elevator_out", "latest_departure",
                                                 "watch_trip", "route_affected"})
        self.assertTrue(all(t.__doc__ for t in self.agent_tools.values()))

    def test_search_uses_saved_limits_even_if_the_model_asks_for_more(self):
        self.trip.preferences = Preferences(max_detour_seconds=120, min_inspection_grade="A")
        with patch.object(self.tools.nav, "find_places", return_value=[]) as search:
            self.agent_tools["find_places"]("food", max_detour_seconds=900, exclude_chains=False,
                                            min_inspection_grade="C")
        self.assertEqual(search.call_args.kwargs, {"cuisine": None, "max_detour_seconds": 120,
                                                   "exclude_chains": True, "min_inspection_grade": "A"})

    def test_found_places_can_be_proposed_confirmed_and_removed(self):
        found = self.agent_tools["find_places"]("bookstore")
        self.assertTrue(found)
        self.assertEqual(self.tools.found, found)
        before = self.trip.route
        self.agent_tools["propose_stop"](found[0]["place_id"])
        self.assertIs(self.trip.route, before)  # nothing changes until the user confirms
        route = self.store.confirm(self.trip, next(iter(self.trip.pending)), True, self.tools.route_through)
        self.assertEqual([s.place_id for s in route.stops], [found[0]["place_id"]])
        self.assertNotEqual(route.polyline, before.polyline)
        self.assertEqual(route.destination, END)
        self.assertEqual(self.store.remove_stop(self.trip, found[0]["place_id"], self.tools.route_through), before)

    def test_model_cannot_propose_a_place_no_search_returned(self):
        self.assertIn("unknown place_id", self.agent_tools["propose_stop"]("made-up"))
        self.assertEqual(self.trip.pending, {})

    def test_stops_are_kept_in_walking_order(self):
        places = {p["place_id"]: p for p in self.agent_tools["find_places"]("bookstore", exclude_chains=True)}
        self.assertGreaterEqual(len(places), 2)
        stops = [self.trip.known_places[i] for i in places]
        self.assertEqual(self.tools.route_through(stops).stops, self.tools.route_through(stops[::-1]).stops)

    def test_routing_outage_leaves_trip_and_proposal_unchanged(self):
        place = self.agent_tools["find_places"]("bookstore")[0]
        self.agent_tools["propose_stop"](place["place_id"])
        before, proposal_id = self.trip.route, next(iter(self.trip.pending))
        with self.assertRaises(RoutingError):
            self.store.confirm(self.trip, proposal_id, True, Mock(side_effect=RoutingError("down")))
        self.assertIs(self.trip.route, before)
        self.assertIn(proposal_id, self.trip.pending)


class Discover(Offline):
    def opt_in(self, **prefs):
        self.trip.preferences = Preferences(discover_opt_in=True, **prefs)

    def test_off_by_default(self):
        self.assertEqual(self.tools.gps_update(START), ([], "not_opted_in"))

    def test_gps_updates_suggest_after_walking_and_never_call_a_model(self):
        self.opt_in(likes=["bookstore"])
        self.assertEqual(self.tools.gps_update(START), ([], "baseline_required"))
        self.assertEqual(self.tools.gps_update(walk(0.05)), ([], "insufficient_movement"))
        self.clock[0] = 60
        suggestions, reason = self.tools.gps_update(walk(0.35))
        self.assertIsNone(reason)
        self.assertEqual(len(suggestions), 1)
        self.assertIn("book", suggestions[0].category)
        self.assertIn(suggestions[0].place_id, self.trip.known_places)  # "Add stop" works on it
        self.assertEqual(self.tools.gps_update(walk(0.7)), ([], "cooldown_active"))
        self.infer.assert_not_called()
        self.model.assert_not_called()

    def test_search_outage_is_not_reported_as_nothing_nearby(self):
        self.opt_in()
        self.tools.gps_update(START)
        with patch.object(self.tools.nav, "_route", side_effect=RoutingError("down")):
            self.assertEqual(self.tools.gps_update(walk(0.5)), ([], SEARCH_UNAVAILABLE))

    def test_explicit_request_uses_the_table_then_the_model(self):
        self.opt_in()
        self.assertIn("book", self.agent_tools["find_similar_places"]("Barnes & Noble")[0]["category"])
        self.infer.assert_not_called()
        self.assertEqual(self.agent_tools["find_similar_places"]("MoMA")[0]["category"], "gallery")
        self.infer.assert_called_once_with("MoMA")

    def test_minimum_grade_does_not_hide_places_without_inspections(self):
        self.opt_in(min_inspection_grade="A")
        self.assertTrue(self.agent_tools["find_similar_places"]("Barnes & Noble"))

    def test_interests_come_from_preferences(self):
        self.assertEqual(discover_categories(Preferences(likes=["Starbucks"], cuisine="thai")),
                         ["independent cafe", "thai"])
        self.assertEqual(len(discover_categories(Preferences())), 3)

    def test_settings_choices_find_places(self):
        for like in ("coffee", "thai", "pizza", "books", "bakery"):
            with self.subTest(like=like):
                trip = self.store.get_or_create()
                trip.preferences = Preferences(discover_opt_in=True, likes=[like])
                tools = TripTools(trip, self.store, now=lambda: 0)
                tools.plan(START, END)
                tools.gps_update(START)
                self.assertEqual(len(tools.gps_update(walk(0.5))[0]), 1)
        self.assertEqual(discover_categories(Preferences(likes=["vegetarian-friendly"])), ["vegetarian restaurant"])


class See(Offline):
    def test_street_and_arrow_come_from_the_route_step(self):
        for step, street, icon in (
            ("Turn right onto E 23rd St", "E 23rd St", "right"),
            ("Head south on Broadway toward E 22nd St", "Broadway", "depart"),
            ("Turn left at Park Ave S\nDestination will be on the right", "Park Ave S", "left"),
            ("Slight left onto St. Marks Pl", "St. Marks Pl", "slight_left"),
            ("Continue straight", None, "straight"),
            ("Destination will be on the right", None, "right"),
        ):
            with self.subTest(step=step):
                self.assertEqual(verified_instruction(step), {"street_name": street, "direction_icon": icon})

    def test_matching_photo_supports_the_step(self):
        self.trip.route.steps = ["Turn right onto E 23rd St", "Turn left onto Broadway"]
        self.assertEqual(self.tools.check_photo(SAMPLE_PNG, 0)["direction_icon"], "right")
        self.assertTrue(self.tools.check_photo(SAMPLE_PNG, 1)["fallback"])
        with self.assertRaises(IndexError):
            self.tools.check_photo(SAMPLE_PNG, 2)

    def test_step_without_a_street_is_described_but_never_confirmed(self):
        self.trip.route.steps = ["Continue straight"]
        self.model.return_value = json.dumps({**json.loads(vision_reply("Broadway")), "scene": "the Brooklyn Bridge"})
        result = self.tools.check_photo(SAMPLE_PNG, 0)
        self.model.assert_called_once()
        self.assertEqual((result["status"], result["fallback"], result["direction_icon"]), ("unsupported", True, None))
        self.assertEqual(result["description"], "This looks like the Brooklyn Bridge.")

    def test_demo_walk_can_be_confirmed_by_a_broadway_sign(self):
        self.tools.plan(LatLng(*search.DEMO_START), LatLng(*search.DEMO_END))
        self.model.return_value = vision_reply("Broadway")
        self.assertEqual(self.tools.check_photo(SAMPLE_PNG, 0)["status"], "supported")
        self.model.return_value = vision_reply("Park Ave")
        self.assertEqual(self.tools.check_photo(SAMPLE_PNG, 0)["status"], "unsupported")
        self.model.return_value = vision_reply("Broadway")
        self.assertEqual(self.tools.check_photo(SAMPLE_PNG, 1)["status"], "unsupported")  # arriving names no street

    def test_agent_tool_needs_an_attached_photo(self):
        self.trip.route.steps = ["Turn right onto E 23rd St"]
        self.assertIn("error", self.agent_tools["analyze_photo"]())
        self.tools.photo = (SAMPLE_PNG, 0)
        self.assertEqual(self.agent_tools["analyze_photo"]()["status"], "supported")

    def test_photo_decoding(self):
        encoded = base64.b64encode(SAMPLE_PNG).decode()
        self.assertEqual(main.decode_photo("data:image/png;base64," + encoded), SAMPLE_PNG)
        for bad in ("", "data:image/png;base64,", "not base64!", "A" * 7_000_000):
            with self.assertRaises(ValueError):
                main.decode_photo(bad)


class InferCategories(unittest.TestCase):
    def test_reads_a_json_list_and_ignores_anything_else(self):
        for text, expected in (('["gallery", "art supply store"]', ["gallery", "art supply store"]),
                               ('Sure: ["a", 4, " "]', ["a"]), ("no idea", []), ("[oops]", [])):
            model = Mock()
            model.invoke.return_value.text = text
            self.assertEqual(agent.infer_categories("X", model), expected)


try:
    from fastapi.testclient import TestClient
except (ImportError, RuntimeError):
    TestClient = None


@unittest.skipIf(TestClient is None, "FastAPI test client not installed")
class Endpoints(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {**OFFLINE, "AWS_REGION": "x", "BEDROCK_MODEL_ID": "x"})
        env.start()
        self.addCleanup(env.stop)
        self.http = TestClient(main.create_app())
        self.ends = {"origin": vars(START), "destination": vars(END)}
        self.trip = self.http.post("/trips", json=self.ends).json()

    def post(self, path, status=200, **body):
        res = self.http.post(path, json=body)
        self.assertEqual(res.status_code, status, res.text)
        return res.json()

    def test_ask_confirm_remove(self):
        def fake_turn(tools, history):
            found = tools["find_places"]("bookstore")
            tools["propose_stop"](found[0]["place_id"])
            return "ok"

        with patch.object(agent, "build_agent", lambda extra_tools: {t.__name__: t for t in extra_tools}), \
                patch.object(agent, "run_turn", fake_turn):
            chat = self.post("/chat", message="books?", trip_id=self.trip["trip_id"], **self.ends)
        place = chat["pending"]["candidate"]
        self.assertIn(place, chat["candidates"])
        base = f"/trips/{self.trip['trip_id']}"
        route = self.post(base + "/confirm", proposal_id=chat["pending"]["proposal_id"], accept=True)
        self.assertEqual([s["place_id"] for s in route["stops"]], [place["place_id"]])
        self.assertEqual(self.post(base + "/remove-stop", place_id=place["place_id"])["stops"], [])
        self.post(base + "/remove-stop", 404, place_id=place["place_id"])

    def test_discover(self):
        prefs = {"discover_opt_in": True, "likes": ["bookstore"]}
        send = lambda at: self.post("/discover", trip_id=self.trip["trip_id"], location=vars(at), preferences=prefs)
        self.assertEqual(send(START), {"suggestions": [], "reason": "baseline_required"})
        self.assertEqual(len(send(walk(0.5))["suggestions"]), 1)
        self.post("/discover", 404, trip_id="nope", location=vars(START))
        self.post("/discover", 422, trip_id=self.trip["trip_id"], location={"lat": 999, "lng": 0})

    def test_see(self):
        photo = "data:image/png;base64," + base64.b64encode(SAMPLE_PNG).decode()
        body = {"trip_id": self.trip["trip_id"], "photo": photo}
        main.store.get(self.trip["trip_id"]).route.steps = ["Turn right onto E 23rd St"]
        with patch("intelligence.vision.default_bedrock_call", return_value=vision_reply("E 23rd St")):
            self.assertEqual(self.post("/see", **body)["status"], "supported")
        with patch("intelligence.vision.default_bedrock_call", side_effect=OSError("down")):
            self.post("/see", 502, **body)
        self.post("/see", 422, **{**body, "step_index": 9})
        self.post("/see", 422, **{**body, "photo": "nope!"})


if __name__ == "__main__":
    unittest.main()
