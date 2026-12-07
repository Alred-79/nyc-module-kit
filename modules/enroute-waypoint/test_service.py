"""What the owner's host loads, the Bedrock label, and the new endpoints. No keys, no network."""
import json
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import service
from backend import agent, elevator_score, main, mta, sandbox
from backend.schemas import LatLng
from backend.state import TripStore
from backend.trip_tools import TripTools
from backend.watch import Watch
from intelligence import vision

MANIFEST = json.loads(Path(__file__).with_name("manifest.json").read_text())


def saved_watch():
    return Watch(data=mta.MtaData(use_saved=True), publish=Mock(),
                 run_check=Mock(side_effect=sandbox.SandboxUnavailable(sandbox.NO_KEY)))


class Manifest(unittest.TestCase):
    def test_everything_it_names_exists(self):
        for entry in MANIFEST["exposes"]:
            self.assertTrue(callable(getattr(service, entry["function"])), entry)
        for kind, name in MANIFEST["verify_handlers"].items():
            self.assertIn(kind, [t["kind"] for t in MANIFEST["report_types"]])
            report, inputs = elevator_score.build(elevator_score.load_cases()[0])
            self.assertEqual(getattr(service, name)(report, inputs)["result"], "verified")
        self.assertEqual(set(MANIFEST["listens"]), set(service.handlers))

    def test_handlers_reach_the_shared_watch(self):
        watch = saved_watch()
        with patch("backend.watch._shared", watch):
            service.handlers["report.verified"]({
                "report_id": "r", "kind": "elevator_out", "verification_id": "v",
                "subject_key": {"type": "station_equipment_id", "value": "EL708"}})
            self.assertEqual(list(watch.avoided), ["r"])
            for job in service.jobs:
                job["run"]()
            service.handlers["report.expired"]({"report_id": "r"})
        self.assertEqual(watch.avoided, {})


class BedrockLabel(unittest.TestCase):
    ENV = {"AWS_REGION": "us-east-2", "BEDROCK_MODEL_ID": "us.amazon.nova-2-lite-v1:0"}

    def test_chat_calls_carry_the_module_name(self):
        fake = SimpleNamespace(ChatBedrockConverse=Mock())
        with patch.dict(os.environ, self.ENV), patch.dict(sys.modules, {"langchain_aws": fake}):
            agent.build_model()
        self.assertEqual(fake.ChatBedrockConverse.call_args.kwargs["request_metadata"], {"module": MANIFEST["module"]})

    def test_photo_calls_carry_the_module_name(self):
        client = Mock()
        client.converse.return_value = {"output": {"message": {"content": [{"text": "{}"}]}}}
        with patch.dict(os.environ, self.ENV), \
                patch.dict(sys.modules, {"boto3": SimpleNamespace(client=Mock(return_value=client))}):
            vision.default_bedrock_call(b"x", "jpeg", "prompt")
        self.assertEqual(client.converse.call_args.kwargs["requestMetadata"], {"module": MANIFEST["module"]})


class ChatReply(unittest.TestCase):
    def test_trip_data_corrects_the_reply(self):
        with patch.dict(os.environ, {"NAV_MODE": "offline"}):
            store = TripStore()
            trip = store.get_or_create()
            tools = TripTools(trip, store, watch=saved_watch())
            tools.plan(LatLng(40.742, -73.9877), LatLng(40.7359, -73.9911))
            by_name = {t.__name__: t for t in tools.agent_tools()}
            place = next(p for p in by_name["find_places"]("restaurant") if p["inspection_grade"] == "A")
            name = place["name"]
            self.assertEqual(tools.check_reply(f"**{name}** has an A+ grade."), f"{name} has an A grade.")
            by_name["propose_stop"](place["place_id"])
            self.assertIn("is not on your route yet", tools.check_reply(f"I've added {name} to your route.", pending=name))
            store.confirm(trip, next(iter(trip.pending)), True, reroute=tools.route_through)
            self.assertEqual(tools.check_reply(f"I've added {name} to your route."), f"I've added {name} to your route.")

    def test_agent_elevator_tools(self):
        store = TripStore()
        trip = store.get_or_create()
        tools = {t.__name__: t for t in TripTools(trip, store, watch=saved_watch()).agent_tools()}
        self.assertIn("EL708", [c["equipment_id"] for c in tools["verify_elevator_out"]("Jay St-MetroTech")["choose_one"]])
        self.assertEqual(tools["verify_elevator_out"]("Jay St-MetroTech", "el708")["result"], "unverifiable")
        self.assertIn("error", tools["verify_elevator_out"]("Jay St-MetroTech", "EL220"))
        self.assertIn("error", tools["latest_departure"]("Church Av", "Kings Hwy (F)", "2026-12-08T00:30:00"))
        saved = tools["watch_trip"]("Jay St-MetroTech", "Kings Hwy (F)", "2026-12-08T00:30:00", True)
        self.assertEqual([t["trip_id"] for t in tools["route_affected"]()["trips"]], [saved["answer"]["trip_id"]])
        status = json.dumps(tools["elevator_status"]("Jay St-MetroTech"))
        self.assertIn("no outage listed", status)

    def test_results_are_written_by_code_not_the_model(self):
        store = TripStore()
        tools = TripTools(store.get_or_create(), store, watch=saved_watch())
        call = {t.__name__: t for t in tools.agent_tools()}
        wrong = "Your report is verified. Leave by 23:45."
        self.assertTrue(tools.needs_lookup(wrong))
        call["verify_elevator_out"]("Jay St-MetroTech", "EL708")
        self.assertFalse(tools.needs_lookup(wrong))
        self.assertIn("is out: not confirmed.", tools.check_reply(wrong))
        self.assertNotIn("23:45", tools.check_reply(wrong))
        for name, args, want in (
                ("latest_departure", ("Jay St", "Kings Hwy (F)", "2026-12-08T00:30:00", True), "Leave by 23:52"),
                ("watch_trip", ("Jay St", "Kings Hwy (F)", "2026-12-08T00:30:00", True), "Saved, and"),
                ("route_affected", (), "Your saved trip leaves by 23:52"),
                ("elevator_status", ("Jay St",), "no outage listed")):
            tools.transit.clear()
            call[name](*args)
            self.assertIn(want, tools.check_reply(wrong))


@unittest.skipIf(main.app is None, "FastAPI is not installed")
class Endpoints(unittest.TestCase):
    def setUp(self):
        try:
            from fastapi.testclient import TestClient
        except (ImportError, RuntimeError):
            self.skipTest("the FastAPI test client is not installed")
        from fastapi import FastAPI
        self.watch, app = saved_watch(), FastAPI()
        app.include_router(main.build_router(self.watch), prefix="/api/enroute-waypoint")
        client = TestClient(app)
        self.get = lambda path, **k: client.get("/api/enroute-waypoint" + path, **k)
        self.post = lambda path, body: client.post("/api/enroute-waypoint" + path, json=body)

    def test_the_elevator_story_over_http(self):
        trip = self.post("/transit-trips", {"origin": "Jay St-MetroTech", "destination": "Kings Hwy (F)",
                                            "arrive_by": "2026-12-08T00:30:00", "step_free": True}).json()["answer"]
        draft = self.post("/intake", {"text": "Elevator EL708 at Jay St is out of service"}).json()["answer"]["draft"]
        for session, want in (("phone-a", "unverifiable"), ("phone-b", "verified")):
            done = self.post("/reports", {"equipment_id": draft["subject_key"]["value"], "session_id": session}).json()
            self.assertEqual(done["verification"]["result"], want)
            self.assertNotIn(session, json.dumps(done))
        hit = self.get(f"/transit-trips/{trip['trip_id']}").json()
        self.assertEqual((hit["state"], hit["start"]), ("at_risk", trip["start"]))
        path = f"/transit-trips/{trip['trip_id']}/confirm"
        after = self.post(path, {"proposal_id": hit["replan"]["proposal_id"], "accept": True})
        self.assertEqual(after.json()["start"], hit["replan"]["start"])
        self.assertEqual(self.post(path, {"proposal_id": hit["replan"]["proposal_id"], "accept": True}).status_code, 404)

    def test_bad_requests(self):
        for path, body, want in (
                ("/reports", {"equipment_id": "EL0", "session_id": "a"}, 422),
                ("/reports", {"equipment_id": "EL708", "session_id": "a", "channel": "replay"}, 422),
                ("/reports", {"equipment_id": "EL708", "session_id": "a", "observed_at": "2026-12-07T01:00:00"}, 422),
                ("/latest-departure", {"origin": "Church Av", "destination": "Jay St", "arrive_by": "2026-12-08T00:30:00"}, 422),
                ("/latest-departure", {"origin": "Jay St", "destination": "Kings Hwy (F)", "arrive_by": "soon"}, 422)):
            self.assertEqual(self.post(path, body).status_code, want, (path, body))
        self.assertEqual(self.get("/transit-trips/nope").status_code, 404)
        for _ in range(20):
            self.post("/reports", {"equipment_id": "EL708", "session_id": "busy"})
        self.assertEqual(self.post("/reports", {"equipment_id": "EL708", "session_id": "busy"}).status_code, 429)
        plan = {"plan": {"step_free": True, "legs": [{"from_stop": "A41S", "to_stop": "F35S", "depart": "x", "arrive": "y"}]}}
        self.assertEqual(self.post("/route-affected", plan).status_code, 422)


if __name__ == "__main__":
    unittest.main()
