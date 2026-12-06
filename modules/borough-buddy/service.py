"""Borough Buddy coordination service: post_intent and list_matches (plan/SHARED.md names).

In memory, deterministic, standard library only. The solver (solve_group),
respond() quorum and re-plans are not built here yet.

Rule 4 of our spec: fewer than 15 opted-in people for an activity, time and area
means no group forms. A demo circle (intent with circle_id) is exempt, and the
log says so.
"""
from datetime import datetime

from matching import PARTS, find_candidate_groups
from venues import find_suitable_venues

MIN_OPTED_IN = 15


def window_slot(window):
    """Turn an intent window [start, end] (ISO times) into a slot like "sat-afternoon"."""
    start = datetime.fromisoformat(window[0])
    day = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[start.weekday()]
    part = PARTS[0] if start.hour < 12 else PARTS[1] if start.hour < 17 else PARTS[2]
    return f"{day}-{part}"


class Service:
    def __init__(self, venues=None):
        self.profiles = {}  # PRIVATE resident profiles, keyed by user_id
        self.intents = {}
        self.plans = {}
        self.log = []  # for the team, never shown to users
        self.venues = venues

    def register_profile(self, profile):
        """Store a person's private matching profile (home, availability, blocks)."""
        self.profiles[profile["id"]] = profile

    def post_intent(self, intent):
        """Ask for a meetup. Intent shape from SHARED.md; area is a coarse cell, never a home."""
        user = intent.get("user_id")
        if user not in self.profiles:
            return {"answer": None, "status": "unknown", "reason": "sign up first"}
        if not self.profiles[user].get("opted_in"):
            return {"answer": None, "status": "unknown", "reason": "opt in to groups first"}
        self.intents[intent["intent_id"]] = dict(intent)
        return {"answer": intent["intent_id"], "status": "ok", "reason": "we'll look for a group"}

    def form_groups(self):
        """Match waiting intents into proposed meetup plans. Returns the new plans."""
        buckets = {}
        for intent in sorted(self.intents.values(), key=lambda i: i["intent_id"]):
            if intent.get("plan_id"):
                continue
            key = (intent["activity"], intent["area"], window_slot(intent["window"]),
                   intent.get("circle_id"))
            buckets.setdefault(key, []).append(intent)

        new = []
        for (activity, area, slot, circle), intents in sorted(buckets.items(), key=lambda kv: str(kv[0])):
            users = sorted({i["user_id"] for i in intents})
            if circle:
                self.log.append(f"{activity}/{area}/{slot}: demo circle {circle}, exempt from the {MIN_OPTED_IN}-person rule")
            elif len(users) < MIN_OPTED_IN:
                self.log.append(f"{activity}/{area}/{slot}: {len(users)} of {MIN_OPTED_IN} opted in, no group yet")
                continue
            # Match only on this slot, so the group's shared time is the one they asked for.
            people = [dict(self.profiles[u], availability=[slot], interests=sorted(set(self.profiles[u]["interests"]) | {activity}))
                      for u in users if slot in self.profiles[u].get("availability", ()) or circle]
            by_user = {i["user_id"]: i for i in intents}
            for group in find_candidate_groups(people):
                need_step_free = any(by_user[u].get("constraints", {}).get("step_free") for u in group["member_ids"])
                need_indoor = any(by_user[u].get("constraints", {}).get("indoor") for u in group["member_ids"])
                picks = find_suitable_venues(group, self.venues, slot=slot,
                                             need_indoor=need_indoor, need_step_free=need_step_free, limit=1)
                if not picks:
                    self.log.append(f"{group['candidate_id']}: no free venue open {slot} nearby")
                    continue
                first = by_user[group["member_ids"][0]]
                plan = {
                    "plan_id": "plan_" + group["candidate_id"][3:],
                    "kind": "meetup",
                    "version": 1,
                    "participants": group["member_ids"],
                    "venue_id": picks[0]["venue_id"],
                    "start": first["window"][0],
                    "end": first["window"][1],
                    "checks": [],
                    "status": "proposed",
                    "stage": "invite",
                    "quorum": len(group["member_ids"]),
                    # Extra fields for the card; all public.
                    "activity": activity,
                    "venue": picks[0],
                    "why": group["activity_tags"],
                }
                self.plans[plan["plan_id"]] = plan
                for u in group["member_ids"]:
                    by_user[u]["plan_id"] = plan["plan_id"]
                new.append(plan)
        return new

    def list_matches(self, user_id):
        """Plans this person is invited to. Public fields only."""
        return [p for _, p in sorted(self.plans.items()) if user_id in p["participants"]]
