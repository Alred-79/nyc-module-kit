import unittest
from datetime import datetime, timedelta, timezone

from ledger import Ledger


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 7, tzinfo=timezone.utc)
        self.ledger = Ledger(clock=lambda: self.now)

    def propose(self, user="person-1"):
        return self.ledger.propose_action(user, type="hearing_reminder", tier="A",
                                          payload={"date": "2026-12-20"}, preview="Add a reminder")

    def test_approval_requires_owner_and_exact_preview_hash(self):
        action = self.propose()
        with self.assertRaises(PermissionError):
            self.ledger.decide(action["action_id"], "approve", plan_hash=action["plan_hash"], user_id="person-2")
        with self.assertRaises(ValueError):
            self.ledger.decide(action["action_id"], "approve", plan_hash="wrong", user_id="person-1")
        self.assertEqual(len(self.ledger.list_pending_approvals("person-1")), 1)
        done = self.ledger.decide(action["action_id"], "approve", plan_hash=action["plan_hash"], user_id="person-1")
        self.assertEqual(done["status"], "executed")
        self.assertTrue(done["receipt"]["simulated"])
        self.assertEqual(self.ledger.list_pending_approvals("person-1"), [])

    def test_repeated_decision_does_not_execute_again(self):
        action = self.propose()
        first = self.ledger.decide(action["action_id"], "approve", plan_hash=action["plan_hash"], user_id="person-1")
        second = self.ledger.decide(action["action_id"], "approve", plan_hash=action["plan_hash"], user_id="person-1")
        self.assertEqual(first, second)

    def test_expiry_and_rejection(self):
        expiring = self.propose()
        rejecting = self.propose()
        rejected = self.ledger.decide(rejecting["action_id"], "reject", plan_hash=rejecting["plan_hash"], user_id="person-1")
        self.assertEqual(rejected["status"], "rejected")
        self.now += timedelta(minutes=15)
        self.assertEqual(self.ledger.list_pending_approvals("person-1"), [])
        expired = self.ledger.decide(expiring["action_id"], "approve", plan_hash=expiring["plan_hash"], user_id="person-1")
        self.assertEqual(expired["status"], "expired")

    def test_mutating_returned_payload_does_not_change_proposal(self):
        action = self.propose()
        action["payload"]["date"] = "2026-12-21"
        pending = self.ledger.list_pending_approvals("person-1")[0]
        self.assertEqual(pending["payload"]["date"], "2026-12-20")

    def test_unsupported_actions_and_ttl_rejected(self):
        with self.assertRaises(ValueError):
            self.ledger.propose_action("person-1", type="submit_filing", tier="A", payload={}, preview="File")
        with self.assertRaises(ValueError):
            self.ledger.propose_action("person-1", type="hearing_reminder", tier="A", payload={}, preview="Add", ttl_seconds=901)

    def test_matching_grant_auto_executes_but_outside_ai_asks(self):
        self.ledger.create_grant("person-1", "hearing_reminder", {"kind": "calendar", "id": "main"},
                                 {"max_per_day": 3}, (self.now + timedelta(days=30)).isoformat())
        auto = self.ledger.propose_action("person-1", type="hearing_reminder", tier="A",
                                          payload={"calendar_id": "main"}, preview="Add")
        self.assertEqual(auto["status"], "executed")
        self.assertTrue(auto["decided_by"].startswith("grant:"))
        asked = self.ledger.propose_action("person-1", type="hearing_reminder", tier="A",
                                           payload={"calendar_id": "main"}, preview="Add",
                                           proposed_by="outside_ai")
        self.assertEqual(asked["status"], "proposed")

    def test_grant_limits_pause_and_undo(self):
        grant = self.ledger.create_grant("person-1", "hearing_reminder", {"kind": "calendar", "id": "main"},
                                         {"max_per_day": 2}, (self.now + timedelta(days=1)).isoformat())
        def offer():
            return self.ledger.propose_action("person-1", type="hearing_reminder", tier="A",
                                              payload={"calendar_id": "main"}, preview="Add")
        first, second = offer(), offer()
        self.assertEqual(offer()["status"], "proposed")
        self.ledger.undo(first["action_id"], user_id="person-1")
        self.ledger.undo(second["action_id"], user_id="person-1")
        self.assertIn("paused_at", self.ledger.list_grants("person-1")[0])
        self.assertEqual(offer()["status"], "proposed")
        self.assertEqual(self.ledger.list_grants("person-1")[0]["uses"], 2)
        self.ledger.revoke_grant(grant["grant_id"], user_id="person-1")
        self.assertEqual(offer()["status"], "proposed")

    def test_user_pause_and_global_switch(self):
        self.ledger.create_grant("person-1", "hearing_reminder", {"kind": "calendar", "id": "main"},
                                 {"max_per_day": 3}, (self.now + timedelta(days=1)).isoformat())
        self.ledger.pause_autonomy("person-1")
        action = self.ledger.propose_action("person-1", type="hearing_reminder", tier="A",
                                            payload={"calendar_id": "main"}, preview="Add")
        self.assertEqual(action["status"], "proposed")
        self.ledger.pause_autonomy("person-1", False)
        self.ledger.autonomy_enabled = False
        action = self.ledger.propose_action("person-1", type="hearing_reminder", tier="A",
                                            payload={"calendar_id": "main"}, preview="Add")
        self.assertEqual(action["status"], "proposed")

    def test_eleventh_automatic_action_asks(self):
        for n in range(10):
            self.ledger.create_grant("person-1", "hearing_reminder", {"kind": "calendar", "id": str(n)},
                                     {"max_per_day": 1}, (self.now + timedelta(days=1)).isoformat())
            action = self.ledger.propose_action("person-1", type="hearing_reminder", tier="A",
                                                payload={"calendar_id": str(n)}, preview="Add")
            self.assertEqual(action["status"], "executed")
        self.ledger.create_grant("person-1", "hearing_reminder", {"kind": "calendar", "id": "11"},
                                 {"max_per_day": 1}, (self.now + timedelta(days=1)).isoformat())
        action = self.ledger.propose_action("person-1", type="hearing_reminder", tier="A",
                                            payload={"calendar_id": "11"}, preview="Add")
        self.assertEqual(action["status"], "proposed")


if __name__ == "__main__":
    unittest.main()
