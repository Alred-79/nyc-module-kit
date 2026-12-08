"""Run against a fresh, migrated test database via BOROUGH_BUDDY_TEST_DATABASE_URL."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import os
import unittest
from unittest.mock import patch
from uuid import uuid4

from cloud_runtime import Supabase, install_cloud_service
from persistence import PostgresStore
from service import Service
from test_service import setup


@unittest.skipUnless(os.getenv("BOROUGH_BUDDY_TEST_DATABASE_URL"), "disposable PostgreSQL database required")
class PostgresPersistenceTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv("BOROUGH_BUDDY_TEST_ADMIN_DATABASE_URL"),
                         "disposable database owner is needed to create synthetic auth users")
    def test_shared_host_delivers_cards_only_to_their_recipient(self):
        from psycopg import connect

        store = PostgresStore(os.environ["BOROUGH_BUDDY_TEST_DATABASE_URL"])
        admin_url = os.environ["BOROUGH_BUDDY_TEST_ADMIN_DATABASE_URL"]
        with connect(admin_url) as owner, store.connect() as runtime:
            database, owner_name = owner.execute("select current_database(), current_user").fetchone()
            self.assertEqual(runtime.execute("select current_database()").fetchone()[0], database)
            self.assertTrue(database.startswith("bb_disposable_"))
            self.assertNotEqual(runtime.execute("select current_user").fetchone()[0], owner_name)
            self.assertFalse(runtime.execute(
                "select has_table_privilege(current_user, 'public.borough_buddy_cards', 'select')"
            ).fetchone()[0])

        fixture, _ = setup(4, circle="builders")
        actors = {intent["user_id"]: str(uuid4()) for intent in fixture.intents.values()}
        outsider = str(uuid4())
        with connect(admin_url) as owner, owner.cursor() as cursor:
            cursor.executemany("insert into auth.users (id) values (%s)",
                               [(actor,) for actor in (*actors.values(), outsider)])

        handlers = {}

        class Bus:
            def subscribe(self, topic, handler):
                handlers[topic] = handler

            def publish(self, topic, payload):
                if topic in handlers:
                    handlers[topic](payload)

        bus = Bus()
        coordinator = Service(venues=fixture.venues, store=store, event_sink=bus.publish,
                              clock=fixture.clock, demo_circle_id="builders")
        supabase = Supabase("https://fixture.supabase.co", "fixture", card_store=store)
        with patch("cloud_runtime.build_cloud_service", return_value=(coordinator, supabase)), \
                patch("cloud_runtime.configure_runtime"):
            install_cloud_service(bus, event_validator=lambda _: False,
                                  route_departure_limit=lambda *_: None)
        for intent in fixture.intents.values():
            source_id = intent["user_id"]
            actor = actors[source_id]
            coordinator.register_profile(dict(fixture.profiles[source_id], id=actor))
            coordinator.post_intent(dict(intent, user_id=actor, intent_id=str(uuid4())))
        plan, = coordinator.form_groups()
        self.assertEqual(store.flush_events(bus.publish), 0, "card publication left pending events")

        for actor in plan["participants"]:
            coordinator.respond(plan["plan_id"], actor, "accept", 1)
        self.assertEqual(coordinator.solve_group(plan["plan_id"])["status"], "confirmed")
        self.assertEqual(store.flush_events(bus.publish), 0, "settlement left pending events")

        for actor in (*actors.values(), outsider):
            with connect(admin_url) as owner:
                owner.execute("set local role authenticated")
                owner.execute("select set_config('request.jwt.claim.sub', %s, true)", (actor,))
                self.assertEqual(str(owner.execute("select auth.uid()").fetchone()[0]), actor)
                cards = owner.execute("select card from public.borough_buddy_cards").fetchall()
                if actor == outsider:
                    self.assertEqual(cards, [])
                else:
                    (card,), = cards
                    self.assertEqual(card["user_id"], actor)
                    self.assertEqual(card["facts"][0]["value"]["status"], "confirmed")

    def test_restart_concurrent_accepts_and_outbox_retry(self):
        store = PostgresStore(os.environ["BOROUGH_BUDDY_TEST_DATABASE_URL"])
        fixture, _ = setup(4, circle="builders")
        now = lambda: datetime(2026, 12, 6, 12, tzinfo=timezone.utc)
        common = dict(venues=fixture.venues, demo_circle_id="builders", clock=now,
                      pseudonym_key=b"p" * 32, store=store)

        def temporarily_unavailable(*_):
            raise ConnectionError("fixture transport down")

        first = Service(event_sink=temporarily_unavailable, **common)
        for profile in fixture.profiles.values():
            first.register_profile(profile)
        for intent in fixture.intents.values():
            self.assertEqual(first.post_intent(intent)["status"], "ok")
        with self.assertLogs("persistence", level="WARNING"):
            plan, = first.form_groups()
        pid, residents = plan["plan_id"], plan["participants"]

        restarted = Service(**common)
        self.assertEqual(restarted.list_matches(residents[0])[0]["plan_id"], pid)
        self.assertEqual(restarted.list_matches("outsider"), [])
        self.assertEqual(restarted.solve_group(pid, actor_id="outsider")["status"], "unknown")
        self.assertEqual(restarted.solve_group(pid, actor_id=residents[0])["status"], "waiting")

        def accept(member):
            return Service(**common).respond(pid, member, "accept", 1)

        with ThreadPoolExecutor(max_workers=4) as executor:
            replies = list(executor.map(accept, residents))
        self.assertTrue(all(reply["status"] == "ok" for reply in replies))
        reply = Service(**common).solve_group(pid, actor_id=residents[0])
        self.assertEqual(reply, {"status": "confirmed", "version": 1, "accepted_count": 4})

        delivered = []
        store.flush_events(lambda topic, payload: delivered.append((topic, payload)))
        self.assertEqual(sum(topic == "negotiation.settled" for topic, _ in delivered), 1)
        self.assertEqual([payload["seq"] for topic, payload in delivered if topic == "negotiation.step"],
                         [1, 2, 3, 4, 5])
        self.assertEqual(store.flush_events(lambda *_: self.fail("already delivered")), 0)
