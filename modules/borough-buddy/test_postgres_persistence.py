"""Run against a fresh, migrated test database via BOROUGH_BUDDY_TEST_DATABASE_URL."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import os
import unittest

from persistence import PostgresStore
from service import Service
from test_service import setup


@unittest.skipUnless(os.getenv("BOROUGH_BUDDY_TEST_DATABASE_URL"), "disposable PostgreSQL database required")
class PostgresPersistenceTests(unittest.TestCase):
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
