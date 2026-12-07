import io
import json
import unittest
from unittest.mock import Mock, patch

from cloud_runtime import Supabase, install_cloud_service
from sponsor_tools import suggest_activity_bedrock
from test_service import setup, TEST_VENUES


class CloudRuntimeTests(unittest.TestCase):
    def test_host_bridge_routes_only_its_cards_and_authenticates_disruptions(self):
        service, _ = setup(4, circle="builders")
        service.event_validator = lambda _: False
        supabase = Mock(spec=Supabase)
        handlers = {}

        class Bus:
            def subscribe(self, topic, handler):
                handlers[topic] = handler

            def publish(self, topic, payload):
                if topic in handlers:
                    handlers[topic](payload)

        bus = Bus()
        jobs = []
        with patch("cloud_runtime.build_cloud_service", return_value=(service, supabase)) as build, \
                patch("cloud_runtime.configure_runtime") as configure:
            self.assertEqual(install_cloud_service(
                bus, event_validator=service.event_validator,
                route_departure_limit=service.route_departure_limit,
                register_discovery_job=jobs.append,
            ), (service, supabase))
            self.assertEqual(build.call_args.kwargs["publish"], bus.publish)
            configure.assert_called_once_with(service)
            self.assertEqual(jobs, [service.plan_neighbor_meetups])

        service.event_sink = bus.publish
        plan, = service.form_groups()
        self.assertEqual(supabase.publish_card.call_count, 4)
        bus.publish("card.ready", {"card_id": "another-module", "facts": []})
        bus.publish("route.affected", {"plan_id": plan["plan_id"]})
        self.assertEqual(supabase.publish_card.call_count, 4)
        self.assertEqual(plan["version"], 1)

    def test_supabase_calls_keep_auth_and_service_credentials_separate(self):
        actor = "e1ecde6f-4cc4-419d-9af2-57f8c6278000"
        calls = []
        responses = iter(({"id": actor}, [{"card": {"title": "Meetup"}}], [], None))

        def open_request(request, timeout):
            calls.append(request)
            return io.BytesIO(json.dumps(next(responses)).encode())

        supabase = Supabase("https://project.supabase.co", "public-key", "sb_secret_example",
                            opener=open_request)
        self.assertEqual(supabase.actor_id("resident-token"), actor)
        self.assertEqual(supabase.list_cards("resident-token"), [{"title": "Meetup"}])
        self.assertEqual(supabase.verified_venues(), [])
        supabase.publish_card({"user_id": actor, "dedupe_key": "meetup", "created_at": "2026-12-07T00:00:00Z"})
        self.assertEqual([r.get_header("Apikey") for r in calls],
                         ["public-key", "public-key", "public-key", "sb_secret_example"])
        self.assertEqual([r.get_header("Authorization") for r in calls],
                         ["Bearer resident-token", "Bearer resident-token", None, None])
        self.assertEqual(json.loads(calls[-1].data)["p_user_id"], actor)

    def test_bedrock_can_only_return_a_listed_activity(self):
        class Client:
            def converse(self, **request):
                self.request = request
                return {"stopReason": "end_turn", "output": {"message": {
                    "content": [{"text": self.output}],
                }}}

        client = Client()
        options = ("board games", "chess")
        client.output = '{"index":1}'
        self.assertEqual(suggest_activity_bedrock(options, client=client, model_id="fixture"), "chess")
        self.assertEqual(client.request["requestMetadata"]["module"], "borough-buddy")
        self.assertNotIn("toolConfig", client.request)
        client.output = '```json\n{"index":0}\n```'
        self.assertEqual(suggest_activity_bedrock(options, client=client, model_id="fixture"), "board games")
        for client.output in ('{"index":true}', '{"index":2}', '{"index":1,"approve":true}', "accept",
                              '```json\n{"index":1}\n```\napproved'):
            self.assertIsNone(suggest_activity_bedrock(options, client=client, model_id="fixture"))

    def test_cloud_catalog_rechecked_and_model_cannot_confirm(self):
        service, _ = setup(4, circle="builders")
        loaded = [dict(venue, good_for=["chess", "board games"]) for venue in TEST_VENUES]
        service.venue_loader = lambda: loaded
        for profile in service.profiles.values():
            profile["interests"] = ["board games", "chess", "private string"]
        inputs = []
        service.activity_planner = lambda choices: inputs.append(choices) or "chess"
        plan, = service.form_groups()
        self.assertEqual(inputs, [("board games", "chess")])
        self.assertEqual(plan["suggested_activity"], "chess")
        self.assertEqual(plan["status"], "proposed")
        for member in plan["participants"]:
            service.respond(plan["plan_id"], member, "accept", 1)
        loaded.clear()
        self.assertEqual(service.solve_group(plan["plan_id"])["reason"], "venue no longer verified")
