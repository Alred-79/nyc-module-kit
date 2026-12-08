import unittest
from datetime import datetime, timezone

from matching import find_candidate_groups, group_violation
from onboarding import (CONSENT_VERSION, OnboardingRejected, availability_slots,
                        profile_from_onboarding)
from service import MIN_OPTED_IN, Service
from venues import load_venues

BUILDING_A = {"building_id": "bldg-a", "lat": 40.4945, "lon": -74.4465}
BUILDING_B = {"building_id": "bldg-b", "lat": 40.4950, "lon": -74.4460}
SAT_WINDOW = ["2026-12-12T14:00:00", "2026-12-12T16:00:00"]  # Saturday afternoon
SATURDAY_AFTERNOON = {"weekday": 6, "startMinute": 13 * 60, "endMinute": 17 * 60}


def onboarding(**overrides):
    record = {
        "isAdult": True, "optedInToPlanning": True, "consentVersion": CONSENT_VERSION,
        "interests": ["board-games", "coffee"], "accessibilityNeeds": [],
        "socialStyle": "easygoing", "availability": [SATURDAY_AFTERNOON],
        "maxGroupSize": 8, "maxWalkMinutes": 15,
    }
    record.update(overrides)
    return record


def code(**kwargs):
    with self_raises() as ctx:
        profile_from_onboarding(**kwargs)
    return ctx.exception.code


class self_raises:
    def __enter__(self):
        return self

    def __exit__(self, kind, value, _tb):
        if kind is not OnboardingRejected:
            raise AssertionError(f"expected OnboardingRejected, got {kind}")
        self.exception = value
        return True


class OnboardingToProfile(unittest.TestCase):
    def test_maps_resident_fields_to_matcher_profile(self):
        p = profile_from_onboarding("u1", onboarding(maxWalkMinutes=10), BUILDING_A)
        self.assertEqual(p["home"], {"lat": 40.4945, "lon": -74.4465})
        self.assertEqual(p["building_id"], "bldg-a")
        self.assertEqual(p["max_travel_km"], 0.8)
        self.assertEqual(p["interests"], ["board games", "coffee"])
        self.assertEqual(p["availability"], ["sat-afternoon"])
        self.assertEqual(p["budget_max"], 0)
        self.assertEqual(p["vibe"], "easygoing")

    def test_free_after_three_covers_afternoon_and_evening(self):
        self.assertEqual(availability_slots([{"weekday": 6, "startMinute": 15 * 60,
                                              "endMinute": 21 * 60}]),
                         ["sat-afternoon", "sat-evening"])
        # Under an hour of overlap does not count as being free that part of day.
        self.assertEqual(availability_slots([{"weekday": 0, "startMinute": 11 * 60 + 30,
                                              "endMinute": 13 * 60}]),
                         ["sun-afternoon"])

    def test_hard_rules_reject_before_matching(self):
        cases = {
            "adult_attestation_required": onboarding(isAdult=False),
            "not_opted_in": onboarding(optedInToPlanning=False),
            "consent_outdated": onboarding(consentVersion="2025-01-01"),
            "no_matchable_time": onboarding(availability=[{"weekday": 1, "startMinute": 0,
                                                           "endMinute": 240}]),
            "invalid_walk_limit": onboarding(maxWalkMinutes=90),
            "invalid_accessibility": onboarding(accessibilityNeeds=["wheelchair; DROP"]),
        }
        for expected, record in cases.items():
            self.assertEqual(code(user_id="u1", onboarding=record, building=BUILDING_A), expected)

    def test_private_fields_and_missing_building_are_refused(self):
        self.assertEqual(code(user_id="u1", onboarding=onboarding(firstName="Maya"),
                              building=BUILDING_A), "unexpected_private_field")
        self.assertEqual(code(user_id="u1", onboarding=onboarding(apartment="4B"),
                              building=BUILDING_A), "unexpected_private_field")
        self.assertEqual(code(user_id="u1", onboarding=onboarding(), building={}),
                         "no_active_building")


def _many(building, n, prefix, **overrides):
    return [profile_from_onboarding(f"{prefix}{i:02d}", onboarding(**overrides), building)
            for i in range(n)]


class MatcherHardRules(unittest.TestCase):
    def test_groups_are_four_to_six_and_never_cross_buildings(self):
        people = _many(BUILDING_A, 13, "a") + _many(BUILDING_B, 11, "b")
        groups = find_candidate_groups(people)
        self.assertTrue(groups)
        building = {p["id"]: p["building_id"] for p in people}
        for g in groups:
            self.assertTrue(4 <= len(g["member_ids"]) <= 6)
            self.assertEqual(len({building[m] for m in g["member_ids"]}), 1)
        mixed = [people[0], people[1], people[2], people[-1]]
        self.assertEqual(group_violation(mixed), "members are in different buildings")

    def test_member_group_size_limit_caps_the_group(self):
        people = _many(BUILDING_A, 6, "a")
        people[0] = profile_from_onboarding("a00", onboarding(maxGroupSize=4), BUILDING_A)
        groups = find_candidate_groups(people)
        for g in groups:
            if "a00" in g["member_ids"]:
                self.assertEqual(len(g["member_ids"]), 4)
        self.assertEqual(group_violation(people), "group is larger than a member allows")

    def test_blocks_from_either_side_keep_people_apart(self):
        people = _many(BUILDING_A, 8, "a")
        people[0] = profile_from_onboarding("a00", onboarding(), BUILDING_A, blocked_ids=["a01"])
        for g in find_candidate_groups(people):
            self.assertFalse({"a00", "a01"} <= set(g["member_ids"]))


def _service(venues):
    return Service(venues=venues, event_validator=lambda _: True,
                   route_departure_limit=lambda *_: datetime(2026, 12, 12, 22, tzinfo=timezone.utc),
                   clock=lambda: datetime(2026, 12, 6, 12, tzinfo=timezone.utc))


def _intent(user_id):
    return {"intent_id": "i_" + user_id, "user_id": user_id, "activity": "board games",
            "area": "nb-downtown", "window": SAT_WINDOW, "group_size": {"min": 4, "max": 6},
            "constraints": {"free_only": True}}


class OnboardingThroughCoordinator(unittest.TestCase):
    def setUp(self):
        self.venues = [dict(v, verified=True, opening_hours_verified=True) for v in load_venues()]

    def _onboard(self, s, n, **overrides):
        ids = [f"u{i:02d}" for i in range(n)]
        for user in ids:
            self.assertEqual(s.register_onboarding(user, onboarding(**overrides), BUILDING_A)["status"], "ok")
            s.post_intent(_intent(user))
        return ids

    def test_onboarded_residents_get_four_to_six_person_proposals(self):
        s = _service(self.venues)
        self._onboard(s, MIN_OPTED_IN)
        plans = s.form_groups()
        self.assertTrue(plans)
        for plan in plans:
            self.assertTrue(4 <= len(plan["participants"]) <= 6)
            self.assertEqual(plan["version"], 1)

    def test_minimum_pool_size_still_applies_to_onboarded_residents(self):
        s = _service(self.venues)
        self._onboard(s, MIN_OPTED_IN - 1)
        self.assertEqual(s.form_groups(), [])
        self.assertIn(f"{MIN_OPTED_IN - 1} of {MIN_OPTED_IN} opted in", s.log[-1])

    def test_step_free_onboarding_need_forces_a_step_free_venue(self):
        # The catalog's reviewed step-free venues are the only ones proposed.
        step_free_ids = {v["venue_id"] for v in self.venues if v.get("step_free") is True}
        s_real = _service(self.venues)
        self._onboard(s_real, MIN_OPTED_IN, accessibilityNeeds=["step-free"])
        plans = s_real.form_groups()
        self.assertTrue(plans)
        for plan in plans:
            self.assertIn(plan["venue_id"], step_free_ids)
        # With no venue reviewed as step-free, there is no plan at all.
        s0 = _service([dict(v, step_free=None) for v in self.venues])
        self._onboard(s0, MIN_OPTED_IN, accessibilityNeeds=["step-free"])
        self.assertEqual(s0.form_groups(), [])
        reviewed = [dict(v, step_free=v["venue_id"] == "nb-kilmer-square") for v in self.venues]
        s = _service(reviewed)
        self._onboard(s, MIN_OPTED_IN, accessibilityNeeds=["step-free"])
        plans = s.form_groups()
        self.assertTrue(plans)
        for plan in plans:
            self.assertEqual(plan["venue_id"], "nb-kilmer-square")

    def test_need_no_venue_has_been_reviewed_for_blocks_the_proposal(self):
        s = _service(self.venues)
        self._onboard(s, MIN_OPTED_IN, accessibilityNeeds=["low-sensory"])
        self.assertEqual(s.form_groups(), [])
        reviewed = [dict(v, accessibility=["low-sensory"]) for v in self.venues]
        s2 = _service(reviewed)
        self._onboard(s2, MIN_OPTED_IN, accessibilityNeeds=["low-sensory"])
        self.assertTrue(s2.form_groups())

    def test_changing_an_onboarding_preference_changes_the_proposal(self):
        s = _service(self.venues)
        self._onboard(s, MIN_OPTED_IN)
        # Everyone now needs step-free access; the earlier venue choice may no
        # longer qualify, and the new plans must respect the new need.
        before = {p["venue_id"] for p in s.form_groups()}
        reviewed = [dict(v, step_free=v["venue_id"] == "nb-kossuth-park") for v in self.venues]
        s2 = _service(reviewed)
        self._onboard(s2, MIN_OPTED_IN, accessibilityNeeds=["step-free"])
        after = {p["venue_id"] for p in s2.form_groups()}
        self.assertEqual(after, {"nb-kossuth-park"})
        self.assertNotEqual(before, after)

    def test_withdrawn_consent_removes_the_profile(self):
        s = _service(self.venues)
        s.register_onboarding("u00", onboarding(), BUILDING_A)
        result = s.register_onboarding("u00", onboarding(optedInToPlanning=False), BUILDING_A)
        self.assertEqual(result, {"status": "rejected", "reason": "not_opted_in"})
        self.assertNotIn("u00", s.profiles)
        self.assertEqual(s.post_intent(_intent("u00"))["reason"], "sign up first")

    def test_rejection_log_carries_only_a_safe_code(self):
        s = _service(self.venues)
        s.register_onboarding("u00", onboarding(firstName="Maya"), BUILDING_A)
        self.assertEqual(s.log[-1], "onboarding rejected: unexpected_private_field")
        self.assertNotIn("Maya", " ".join(s.log))


class VersionScopedApprovals(unittest.TestCase):
    def setUp(self):
        venues = [dict(v, verified=True, opening_hours_verified=True) for v in load_venues()]
        self.s = _service(venues)
        for i in range(MIN_OPTED_IN):
            self.s.register_onboarding(f"u{i:02d}", onboarding(), BUILDING_A)
            self.s.post_intent(_intent(f"u{i:02d}"))
        self.plan = self.s.form_groups()[0]
        self.ids = self.plan["participants"]

    def test_stale_version_response_is_refused(self):
        r = self.s.respond(self.plan["plan_id"], self.ids[0], "accept", 2)
        self.assertEqual(r["status"], "stale")

    def test_approvals_from_an_older_version_never_count(self):
        pid = self.plan["plan_id"]
        for user in self.ids[:3]:
            self.s.respond(pid, user, "accept", 1)
        # Simulate a code path that bumps the version without clearing approvals.
        self.s.plans[pid]["version"] = 2
        self.s.respond(pid, self.ids[3], "accept", 2)
        result = self.s.solve_group(pid)
        self.assertEqual(result["status"], "waiting")
        self.assertEqual(result["accepted_count"], 1)

    def test_quorum_of_current_version_approvals_confirms(self):
        pid = self.plan["plan_id"]
        for user in self.ids[:4]:
            self.s.respond(pid, user, "accept", 1)
        result = self.s.solve_group(pid)
        self.assertEqual(result["status"], "confirmed")
        self.assertEqual(result["accepted_count"], 4)
        self.assertNotIn("approved_versions", self.s.list_matches(self.ids[0])[0])

    def test_declining_after_accepting_withdraws_the_approval(self):
        pid = self.plan["plan_id"]
        for user in self.ids[:4]:
            self.s.respond(pid, user, "accept", 1)
        self.s.respond(pid, self.ids[0], "decline", 1)
        self.assertEqual(self.s.solve_group(pid)["accepted_count"], 3)


if __name__ == "__main__":
    unittest.main()
