import unittest
import json

from persistence import _restore, _snapshot
from replay import cross_group_fixture
from service import Service


class CrossGroupMeetups(unittest.TestCase):
    def setUp(self):
        self.service, self.previous = cross_group_fixture()

    def discover(self):
        count = self.service.plan_neighbor_meetups()["proposals_created"]
        self.assertGreater(count, 0)
        return [plan for plan in self.service.plans.values() if plan.get("_fresh_group")]

    def test_discovery_remixes_past_groups_without_duplicate_invitations(self):
        groups = self.discover()
        previous = [set(plan["participants"]) for plan in self.previous]
        roster = []
        for group in groups:
            members = set(group["participants"])
            self.assertTrue(all(not members <= earlier for earlier in previous))
            self.assertGreaterEqual(sum(bool(members & earlier) for earlier in previous), 2)
            roster.extend(members)
        self.assertEqual(len(roster), len(set(roster)))
        self.assertEqual(self.service.plan_neighbor_meetups(), {"proposals_created": 0})

    def test_new_version_requires_fresh_quorum_and_creates_one_private_event(self):
        plan = self.discover()[0]
        pid, members = plan["plan_id"], plan["participants"]
        self.service.respond(pid, members[0], "accept", 1)
        draft = self.service.draft_member_counter(pid, members[1], 1, "start at 3 pm")
        self.assertEqual(draft["status"], "draft")
        self.assertEqual(self.service.respond(pid, members[1], "counter", 1, draft["counter"])["version"], 2)
        self.assertEqual(self.service.respond(pid, members[0], "accept", 1)["status"], "stale")
        for member in members[:-1]:
            self.service.respond(pid, member, "accept", 2)
        self.assertEqual(self.service.list_meetup_events(members[0]), [])
        self.assertEqual(self.service.respond(pid, members[-1], "accept", 2)["status"], "confirmed")
        event, = self.service.list_meetup_events(members[0])
        self.assertEqual(event["version"], 2)
        self.assertEqual(event["start"], "2026-12-19T15:00:00-05:00")
        self.assertEqual(self.service.list_meetup_events("outsider"), [])
        self.assertEqual(self.service.solve_group(pid, actor_id=members[-1])["status"], "confirmed")
        self.assertEqual(self.service.list_meetup_events(members[0]), [event])
        settled = [row for row in self.service.events
                   if row["name"] == "negotiation.settled" and row["plan_id"] == pid]
        self.assertEqual(len(settled), 1)
        card = self.service.events[-1]["facts"][0]["value"]
        self.assertEqual(card["event"], event)
        self.assertNotIn("participants", event)
        restarted = Service(pseudonym_key=self.service.pseudonym_key)
        _restore(restarted, json.loads(json.dumps(_snapshot(self.service))))
        self.assertEqual(restarted.list_meetup_events(members[0]), [event])
        self.assertEqual(restarted.list_meetup_events("outsider"), [])

    def test_conflicting_confirmed_meetup_reduces_the_eligible_pool(self):
        self.previous[0]["start"] = "2026-12-19T14:00:00-05:00"
        self.previous[0]["end"] = "2026-12-19T16:00:00-05:00"
        self.assertEqual(self.service.plan_neighbor_meetups(), {"proposals_created": 0})

    def test_consent_change_blocks_confirmation(self):
        plan = self.discover()[0]
        pid, members = plan["plan_id"], plan["participants"]
        for member in members[:-1]:
            self.service.respond(pid, member, "accept", 1)
        self.service.profiles[members[0]]["opted_in"] = False
        self.assertEqual(self.service.respond(pid, members[-1], "accept", 1)["status"], "cancelled")
        self.assertEqual(self.service.list_meetup_events(members[-1]), [])

    def test_confirmation_excludes_member_who_declined(self):
        for profile in self.service.profiles.values():
            profile["max_group_size"] = 6
        plan = next(p for p in self.discover() if len(p["participants"]) > 4)
        pid, members = plan["plan_id"], plan["participants"]
        self.service.respond(pid, members[0], "decline", 1)
        for member in members[1:5]:
            self.service.respond(pid, member, "accept", 1)
        self.assertEqual(len(self.service.list_meetup_events(members[1])), 1)
        self.assertEqual(self.service.list_meetup_events(members[0]), [])
