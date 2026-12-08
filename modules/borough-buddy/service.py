"""Deterministic Borough Buddy coordination and consent service.

Matching, quorum, re-planning, and consent are plain code. Optional model
adapters are kept separate and can only draft text; they cannot change plans.
"""
from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import json
import re
import secrets
from zoneinfo import ZoneInfo

from matching import PARTS, distance_km, find_candidate_groups, group_violation, ineligible_reason
from onboarding import INTEREST_TAGS, OnboardingRejected, PART_MINUTES, profile_from_onboarding
from persistence import persisted
from residents import INTERESTS
from venues import find_suitable_venues, load_venues

MIN_OPTED_IN = 15
MAX_COUNTER_ROUNDS = 3
LOCAL_TIMEZONE = ZoneInfo("America/New_York")
DISCOVERY_DAYS = 7
INTENT_FIELDS = {"intent_id", "user_id", "activity", "area", "window", "group_size",
                 "constraints", "circle_id", "expires_at"}
MEETUP_ACTIVITIES = set(INTERESTS) | set(INTEREST_TAGS.values())


REPORT_KIND_WORDS = {"elevator_out": "elevator report", "flood": "flood report"}
OFFICIAL_STANCE = {
    "agrees": "agrees with the report",
    "disagrees": "disagrees with the report",
    "silent": "has no record either way",
}
_SOURCE_NAME_UNSAFE = re.compile(r"[^A-Za-z0-9 .,&()/'-]")


def _clean_source_name(name):
    """A short official source label; anything unusual is dropped, never echoed."""
    if not isinstance(name, str) or _SOURCE_NAME_UNSAFE.search(name):
        return None
    cleaned = " ".join(name.split())
    return cleaned if 0 < len(cleaned) <= 40 else None


def _as_of_label(value):
    """'22:38 ET on Dec 12' in New York time; None unless timezone-aware ISO."""
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if moment.utcoffset() is None:
        return None
    local = moment.astimezone(LOCAL_TIMEZONE)
    return f"{local:%H:%M} ET on {local:%b} {local.day}"


def _local_window_start(window):
    start = datetime.fromisoformat(window[0])
    return start.astimezone(LOCAL_TIMEZONE) if start.tzinfo else start


def window_slot(window):
    start = _local_window_start(window)
    day = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[start.weekday()]
    part = PARTS[0] if start.hour < 12 else PARTS[1] if start.hour < 17 else PARTS[2]
    return f"{day}-{part}"


def _meetup_time(value):
    moment = datetime.fromisoformat(value)
    return moment.astimezone(LOCAL_TIMEZONE) if moment.tzinfo else moment.replace(tzinfo=LOCAL_TIMEZONE)


class Service:
    def __init__(self, venues=None, demo_circle_id=None, event_validator=None, event_sink=None,
                 clock=None, pseudonym_key=None, route_departure_limit=None, counter_writer=None,
                 venue_loader=None, activity_planner=None, store=None, report_lookup=None):
        self.store = store
        # Host-wired to the owner's report_query: (report_id, verification_id) ->
        # {"report": Report, "verification": Verification}. Display-only; see
        # _report_source_line.
        self.report_lookup = report_lookup
        self.profiles = {}
        self.intents = {}
        self.plans = {}
        self.log = []
        self.events = []
        self.venues = venues
        self.venue_loader = venue_loader
        self.activity_planner = activity_planner
        self.demo_circle_id = demo_circle_id
        self.event_validator = event_validator
        self.event_sink = event_sink
        self.route_departure_limit = route_departure_limit
        self.counter_writer = counter_writer
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.pseudonym_key = pseudonym_key or secrets.token_bytes(32)
        self.building_groups = {}
        self.building_group_members = {}
        self.negotiations = {}
        self._card_revisions = {}
        self._negotiation_sequences = {}

    def _emit(self, name, payload):
        event = {"name": name, **payload}
        self.events.append(event)
        if self.event_sink:
            self.event_sink(name, payload)
        return event

    def _timestamp(self):
        return self.clock().astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    def _next_negotiation_seq(self, plan_id):
        seq = self._negotiation_sequences.get(plan_id, 0) + 1
        self._negotiation_sequences[plan_id] = seq
        return seq

    def _publish_plan_cards(self, plan):
        """Publish one private shared-card projection per participant.

        The injected event_sink should be the host's durable ``publish`` function.
        Each recipient gets their own Card; resident IDs and decline choices are
        not copied into the group-visible participant summary.
        """
        plan_id = plan["plan_id"]
        revision = self._card_revisions.get(plan_id, 0) + 1
        self._card_revisions[plan_id] = revision
        for user_id in sorted(plan["participants"]):
            self._emit("card.ready", self._plan_card(plan, user_id, revision))

    def _plan_card(self, plan, user_id, revision):
        created_at = self._timestamp()
        venue = plan.get("venue") or {}
        participants = []
        my_status = "waiting"
        for member in sorted(plan["participants"]):
            response = plan.get("responses", {}).get(member)
            if member in plan["approvals"]:
                status = "accepted"
            elif response != "decline" and member in plan.get("_countered_by", ()):
                status = "countering"
            else:
                # A decline is private. Other members continue to see waiting.
                status = "waiting"
            if member == user_id:
                my_status = plan.get("responses", {}).get(member, status)
                if my_status == "accept":
                    my_status = "accepted"
                elif my_status == "decline":
                    my_status = "declined"
                elif my_status == "counter":
                    my_status = "countering"
            participants.append({"member": self._plan_pseudonym(plan["plan_id"], member), "status": status})
        participants.sort(key=lambda item: item["member"])
        checked_route_change = any(check.get("type") == "route_affected" for check in plan.get("checks", ()))
        update_reason = (
            "A checked route change requires a new plan review."
            if checked_route_change
            else "A member counterproposal requires a new plan review."
        ) if plan["version"] > 1 else None
        update_source = plan.get("_update_source") if checked_route_change else None

        value = {
            "plan_id": plan["plan_id"],
            "version": plan["version"],
            "status": plan["status"],
            "stage": plan.get("stage"),
            "activity": plan.get("activity"),
            "suggested_activity": plan.get("suggested_activity"),
            "update_reason": update_reason,
            "update_source": update_source,
            "venue": {
                key: venue[key]
                for key in ("venue_id", "name", "kind", "lat", "lon")
                if key in venue
            },
            "start": plan["start"],
            "end": plan["end"],
            "quorum": plan["quorum"],
            "accepted_count": len(plan["approvals"]),
            "my_status": my_status,
            "participant_status": participants,
        }
        if plan.get("_fresh_group"):
            event = self._meetup_event_for(plan, user_id)
            if event:
                value["event"] = event
        serialized = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        raw_hash = "sha256:" + hashlib.sha256(serialized.encode("utf-8")).hexdigest()
        place = {
            "place_id": plan["venue_id"],
            "address": venue.get("name"),
            "borough": None,
            "bin": None,
            "bbl": None,
            "block": None,
            "lot": None,
            "lat": venue.get("lat"),
            "lon": venue.get("lon"),
            "cb": None,
            "council_district": None,
            "precinct": None,
            "nta": None,
            "school_district": None,
            "evac_zone": None,
            "stations": [],
            "elevators": [],
            "segments": [],
            "as_of": {"borough-buddy-plan": created_at},
        }
        fact = {
            "kind": "borough_buddy.meetup",
            "place": place,
            "value": value,
            "source": "borough-buddy-plan",
            "valid_from": plan["start"],
            "valid_to": plan["end"],
            "known_at": created_at,
            "fetched_at": created_at,
            "raw_hash": raw_hash,
        }
        identity = f"{plan['plan_id']}:{user_id}"
        identity_hash = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        version_hash = hashlib.sha256(f"{identity}:{plan['version']}:{revision}".encode("utf-8")).hexdigest()
        if plan["status"] == "cancelled":
            title = "This Borough Buddy meetup was cancelled"
            kind = "alert"
            expires_at = (self.clock().astimezone(timezone.utc) + timedelta(days=7)).isoformat().replace("+00:00", "Z")
        elif plan["status"] == "confirmed":
            title = ("Your Borough Buddy meetup is confirmed"
                     if not plan.get("_fresh_group") or my_status == "accepted"
                     else "This Borough Buddy invitation is closed")
            kind = "brief_item"
            expires_at = plan.get("end")
        elif plan["version"] > 1:
            title = "Review the updated Borough Buddy plan"
            kind = "replan"
            expires_at = plan.get("respond_by")
        else:
            title = "Review your Borough Buddy invitation"
            kind = "match"
            expires_at = plan.get("respond_by")
        why_mine = (
            f"{update_reason} Every member must respond to the current version."
            if plan["version"] > 1 and plan["status"] != "confirmed"
            else "You opted into neighbor meetups; review this proposal and respond only if you want to join."
        )
        if plan["status"] == "confirmed":
            why_mine = ("The group reached its acceptance quorum. Check your own response before attending."
                        if not plan.get("_fresh_group") or my_status == "accepted"
                        else "The group has confirmed with the neighbors who accepted.")
        elif plan["status"] == "cancelled":
            why_mine = "This meetup will no longer take place."
        return {
            "card_id": "borough-buddy-" + version_hash,
            "user_id": user_id,
            "kind": kind,
            "title": title,
            "why_mine": why_mine,
            "facts": [fact],
            "action_ids": [],
            "priority": 1 if plan["status"] in ("proposed", "changed") else 0,
            "created_at": created_at,
            "dedupe_key": "borough-buddy-" + identity_hash,
            "expires_at": expires_at,
        }

    def _past_cutoff(self, plan):
        deadline = datetime.fromisoformat(plan["respond_by"])
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        return self.clock().astimezone(timezone.utc) >= deadline.astimezone(timezone.utc)

    @persisted(write=True)
    def register_profile(self, profile):
        self.profiles[profile["id"]] = profile

    @persisted(write=True)
    def register_onboarding(self, user_id, onboarding, building, *, blocked_ids=(), suspended=False):
        """Accept the resident API's onboarding fields for one signed-in user.

        The host supplies user_id, the caller's one active building and block
        list out-of-band. Hard rules are applied before the profile is stored;
        a rejected record removes any earlier profile so a withdrawn consent or
        attestation stops future matching at once.
        """
        try:
            profile = profile_from_onboarding(user_id, onboarding, building,
                                              blocked_ids=blocked_ids, suspended=suspended)
        except OnboardingRejected as rejected:
            if isinstance(user_id, str):
                self.profiles.pop(user_id, None)
            self.log.append(f"onboarding rejected: {rejected.code}")
            return {"status": "rejected", "reason": rejected.code}
        self.profiles[user_id] = profile
        return {"status": "ok", "slots": len(profile["availability"])}

    @persisted(write=True)
    def post_intent(self, intent):
        user = intent.get("user_id")
        if user not in self.profiles:
            return {"answer": None, "status": "unknown", "reason": "sign up first"}
        if not self.profiles[user].get("opted_in"):
            return {"answer": None, "status": "unknown", "reason": "opt in to groups first"}
        intent = {key: value for key, value in intent.items() if key in INTENT_FIELDS}
        if intent["intent_id"] in self.intents:
            old = self.intents[intent["intent_id"]]
            if {key: old[key] for key in old if key in INTENT_FIELDS} == intent:
                return {"answer": intent["intent_id"], "status": "ok", "reason": "we'll look for a group"}
            return {"answer": None, "status": "conflict", "reason": "intent id already used"}
        self.intents[intent["intent_id"]] = dict(intent)
        return {"answer": intent["intent_id"], "status": "ok", "reason": "we'll look for a group"}

    def _current_venues(self):
        return self.venue_loader() if self.venue_loader else self.venues

    def _suggest_activity(self, members, venue):
        shared = set.intersection(*(set(self.profiles[member]["interests"]) for member in members))
        choices = tuple(sorted(shared & set(INTERESTS) & set(venue.get("good_for", ())))[:5])
        if len(choices) < 2:
            return None
        try:
            suggestion = self.activity_planner(choices)
        except Exception:
            self.log.append("Optional activity planner unavailable.")
            return None
        return suggestion if isinstance(suggestion, str) and suggestion in choices else None

    def _conflicts_with_meetup(self, user, start, end, *, exclude=None, fresh_only=False):
        for plan in self.plans.values():
            if (plan["plan_id"] == exclude or user not in plan["participants"]
                    or (fresh_only and not plan.get("_fresh_group"))):
                continue
            if plan["status"] == "confirmed":
                if user not in _current_approvals(plan):
                    continue
            elif (plan["status"] not in ("proposed", "changed") or self._past_cutoff(plan)
                  or plan.get("responses", {}).get(user) == "decline"):
                continue
            if start < _meetup_time(plan["end"]) and _meetup_time(plan["start"]) < end:
                return True
        return False

    def _fresh_window(self, intent, profile, slot):
        try:
            start, end = map(_meetup_time, intent["window"])
            if intent.get("expires_at") and _meetup_time(intent["expires_at"]) <= self.clock():
                return None
        except (KeyError, TypeError, ValueError):
            return None
        day_start = start.replace(hour=0, minute=0, second=0, microsecond=0)
        lo, hi = PART_MINUTES[slot.split("-", 1)[1]]
        start, end = max(start, day_start + timedelta(minutes=lo)), min(end, day_start + timedelta(minutes=hi))
        windows = profile.get("availability_windows")
        if windows is not None:
            weekday = (day_start.weekday() + 1) % 7
            possible = [(max(start, day_start + timedelta(minutes=lower)),
                         min(end, day_start + timedelta(minutes=upper)))
                        for day, lower, upper in windows if day == weekday]
            if not possible:
                return None
            start, end = max(possible, key=lambda span: (span[1] - span[0], -span[0].timestamp()))
        if end <= start or start - timedelta(hours=48) <= self.clock():
            return None
        return start, end

    def _fresh_venues(self, venue_records, profiles, activity):
        needs = set().union(*(profile.get("accessibility", ()) for profile in profiles))
        return [venue for venue in venue_records
                if activity in (venue.get("good_for") or ())
                and needs - {"step-free"} <= set(venue.get("accessibility") or ())
                and all(distance_km(profile["home"], venue) <= profile["max_travel_km"]
                        for profile in profiles)]

    def _fresh_fit(self, group, by_user, windows, venues, earlier_groups):
        ids = group["member_ids"]
        members = set(ids)
        if any(members <= earlier for earlier in earlier_groups):
            return None
        for user in ids:
            size = by_user[user].get("group_size") or {}
            if (not isinstance(size, dict) or type(size.get("min", 4)) is not int
                    or type(size.get("max", 6)) is not int
                    or not 4 <= size.get("min", 4) <= size.get("max", 6) <= 6
                    or len(ids) > size.get("max", 6)):
                return None
        start, end = max(windows[u][0] for u in ids), min(windows[u][1] for u in ids)
        if end <= start or any(self._conflicts_with_meetup(u, start, end) for u in ids):
            return None
        profiles = [self.profiles[u] for u in ids]
        constraints = [by_user[u].get("constraints") or {} for u in ids]
        indoor = any(c.get("indoor") for c in constraints)
        step_free = any(c.get("step_free") for c in constraints) or any(
            "step-free" in p.get("accessibility", ()) for p in profiles)
        picks = find_suitable_venues(group, self._fresh_venues(venues, profiles, by_user[ids[0]]["activity"]),
                                    slot=group["time_slots"][0], need_indoor=indoor,
                                    need_step_free=step_free, limit=1)
        if picks:
            return start, end, picks[0], indoor, step_free
        return None

    @persisted(write=True)
    def plan_neighbor_meetups(self):
        """Run discovery for opted-in residents. Call from a trusted host job."""
        now = self.clock().astimezone(LOCAL_TIMEZONE)
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        occupied = {member for plan in self.plans.values()
                    if plan.get("_fresh_group") and (
                        (plan["status"] in ("proposed", "changed") and not self._past_cutoff(plan))
                        or (plan["status"] == "confirmed" and _meetup_time(plan["end"]) > now))
                    for member in (plan["participants"] if plan["status"] != "confirmed"
                                   else _current_approvals(plan))}
        generated = set()
        for profile in self.profiles.values():
            building = profile.get("building_id")
            if not building or profile["id"] in occupied or ineligible_reason(profile):
                continue
            for offset in range(DISCOVERY_DAYS + 1):
                date = midnight + timedelta(days=offset)
                weekday = (date.weekday() + 1) % 7
                for day, lower, upper in profile.get("availability_windows", ()):
                    if day != weekday:
                        continue
                    for part_from, part_to in PART_MINUTES.values():
                        start = date + timedelta(minutes=max(lower, part_from))
                        end = date + timedelta(minutes=min(upper, part_to))
                        if end - start < timedelta(hours=1) or start <= now + timedelta(hours=48):
                            continue
                        window = [start.isoformat(), end.isoformat()]
                        for activity in sorted(set(profile["interests"]) & MEETUP_ACTIVITIES):
                            identity = json.dumps([profile["id"], activity, window], separators=(",", ":"))
                            intent_id = "discovery_" + hmac.new(
                                self.pseudonym_key, ("discovery\0" + identity).encode(), hashlib.sha256,
                            ).hexdigest()
                            if intent_id in self.intents:
                                continue
                            self.intents[intent_id] = {
                                "intent_id": intent_id, "user_id": profile["id"], "area": building,
                                "activity": activity, "window": window,
                            }
                            generated.add(intent_id)
        try:
            plans = self.form_groups(fresh=True, unavailable_users=occupied)
        finally:
            for intent_id in generated:
                if not self.intents[intent_id].get("plan_id"):
                    del self.intents[intent_id]
        return {"proposals_created": len(plans)}

    @persisted(write=True)
    def form_groups(self, *, fresh=False, unavailable_users=()):
        """Run matching. The host schedules fresh discovery for new-neighbor meetups."""
        venues = self._current_venues()
        if venues is None:
            venues = load_venues()
        venues_by_id = {venue["venue_id"]: venue for venue in venues}
        remaining_model_calls = 3
        buckets = {}
        for intent in sorted(self.intents.values(), key=lambda i: i["intent_id"]):
            if intent.get("plan_id") or intent["user_id"] in unavailable_users:
                continue
            profile = self.profiles.get(intent["user_id"])
            if profile is None:
                continue
            try:
                window = intent["window"]
                date = _local_window_start(window).date().isoformat()
                slot = window_slot(window)
            except (KeyError, IndexError, ValueError, TypeError):
                self.log.append("Skipped an intent with an invalid time window.")
                continue
            if fresh:
                if (not isinstance(intent.get("activity"), str)
                        or not isinstance(intent.get("area"), str)
                        or not isinstance(intent.get("constraints") or {}, dict)
                        or not profile.get("building_id") or ineligible_reason(profile)
                        or slot not in profile["availability"]
                        or intent["activity"] not in profile["interests"]
                        or intent["activity"] not in MEETUP_ACTIVITIES):
                    continue
                window = self._fresh_window(intent, profile, slot)
                if window is None or self._conflicts_with_meetup(intent["user_id"], *window):
                    continue
            key = (intent["activity"], intent["area"], date, slot,
                   None if fresh else intent.get("circle_id"),
                   profile.get("building_id") if fresh else None)
            buckets.setdefault(key, []).append(intent)
        new = []
        invited = set()
        ordered = sorted(buckets.items(), key=lambda item: (item[0][2], str(item[0])) if fresh else str(item[0]))
        for (activity, area, _date, slot, circle, building), intents in ordered:
            by_user = {i["user_id"]: i for i in intents
                       if not i.get("plan_id") and (not fresh or i["user_id"] not in invited)}
            users = sorted(by_user)
            demo_circle = bool(circle and circle == self.demo_circle_id and len(users) == 4)
            if demo_circle:
                self.log.append(f"{activity}/{area}/{slot}: demo circle {circle}, exempt from the {MIN_OPTED_IN}-person rule")
            elif len(users) < MIN_OPTED_IN:
                if not fresh:
                    self.log.append(f"{activity}/{area}/{slot}: {len(users)} of {MIN_OPTED_IN} opted in, no group yet")
                continue
            people = [dict(self.profiles[u], availability=[slot], interests=sorted(set(self.profiles[u]["interests"]) | {activity}))
                      for u in users if slot in self.profiles[u].get("availability", ()) or demo_circle]
            windows = {u: self._fresh_window(by_user[u], self.profiles[u], slot) for u in users} if fresh else {}
            earlier_groups = [set(p["participants"]) for p in self.plans.values()
                              if p["status"] == "confirmed" or (
                                  p["status"] in ("proposed", "changed") and not self._past_cutoff(p)
                              )] if fresh else []
            fits = {}

            def eligible_group(candidate, final):
                members = tuple(candidate["member_ids"])
                if members not in fits:
                    fits[members] = self._fresh_fit(candidate, by_user, windows, venues, earlier_groups)
                return fits[members] is not None and (not final or all(
                    len(members) >= (by_user[u].get("group_size") or {}).get("min", 4)
                    for u in members))

            for group in find_candidate_groups(people, eligible_group=eligible_group if fresh else None):
                ids = group["member_ids"]
                if fresh:
                    common_start, common_end, venue, need_indoor, need_step_free = fits[tuple(ids)]
                else:
                    constraints = [by_user[u].get("constraints", {}) for u in ids]
                    need_indoor = any(c.get("indoor") for c in constraints)
                    needs = set().union(*(self.profiles[u].get("accessibility", ()) for u in ids))
                    need_step_free = any(c.get("step_free") for c in constraints) or "step-free" in needs
                    eligible = [v for v in venues if needs - {"step-free"} <= set(v.get("accessibility", ()))]
                    picks = find_suitable_venues(group, eligible, slot=slot, need_indoor=need_indoor,
                                                need_step_free=need_step_free, limit=1)
                    if not picks:
                        self.log.append(f"{group['candidate_id']}: no eligible free venue open {slot} nearby")
                        continue
                    venue = picks[0]
                    try:
                        starts = [datetime.fromisoformat(by_user[u]["window"][0]) for u in ids]
                        ends = [datetime.fromisoformat(by_user[u]["window"][1]) for u in ids]
                        common_start, common_end = max(starts), min(ends)
                        if common_end <= common_start:
                            self.log.append(f"{group['candidate_id']}: no exact shared time window")
                            continue
                    except (KeyError, ValueError, TypeError):
                        self.log.append(f"{group['candidate_id']}: invalid time window")
                        continue
                    if any(self._conflicts_with_meetup(u, _meetup_time(common_start.isoformat()),
                                                       _meetup_time(common_end.isoformat()), fresh_only=True)
                           for u in ids):
                        continue
                # A recurring cohort must never replace the previous plan or
                # make an older version's actions apply to a new gathering.
                intent_ids = sorted(by_user[user]["intent_id"] for user in ids)
                identity = json.dumps(intent_ids, separators=(",", ":"))
                plan_id = "plan_" + hmac.new(
                    self.pseudonym_key, ("meetup\0" + identity).encode(), hashlib.sha256,
                ).hexdigest()[:32]
                plan = {"plan_id": plan_id, "kind": "meetup", "version": 1,
                    "participants": ids, "venue_id": venue["venue_id"],
                    "start": common_start.isoformat(), "end": common_end.isoformat(), "legs": None,
                    "checks": [], "status": "proposed", "stage": "invite",
                    "quorum": min(4, len(ids)),
                    "respond_by": (common_start - timedelta(hours=48)).isoformat(),
                    "activity": activity,
                    "venue": venue, "why": group["activity_tags"],
                    "approvals": [], "approved_versions": {}, "responses": {}, "round": 0,
                    "_candidate": group, "_slot": slot,
                    "_need_indoor": need_indoor,
                    "_need_step_free": need_step_free,
                    "_countered_by": [], "_counter_rounds": 0, "_route_changes": set()}
                if fresh:
                    plan.update(_fresh_group=True, _building_id=building,
                                _original_window=[common_start.isoformat(), common_end.isoformat()])
                    plan["quorum"] = max((by_user[u].get("group_size") or {}).get("min", 4) for u in ids)
                    invited.update(ids)
                if self.activity_planner and remaining_model_calls:
                    remaining_model_calls -= 1
                    suggestion = self._suggest_activity(ids, venues_by_id[plan["venue_id"]])
                    if suggestion:
                        plan["suggested_activity"] = suggestion
                self.plans[plan_id] = plan
                for u in ids:
                    by_user[u]["plan_id"] = plan_id
                new.append(plan)
                self._emit("negotiation.step", {"plan_id": plan_id, "version": 1, "round": 0,
                    "seq": self._next_negotiation_seq(plan_id), "actor": "solver", "kind": "propose", "text": "A meetup was proposed.",
                    "reason": "Shared activity, time and public venue.", "ts": self._timestamp()})
                self._publish_plan_cards(plan)
        return new

    def _fresh_plan_venues(self, plan, members, start, end):
        profiles = [self.profiles.get(user) for user in members]
        if any(p is None or ineligible_reason(p)
               or p.get("building_id") != plan["_building_id"]
               or plan["activity"] not in p["interests"]
               or plan["_slot"] not in p["availability"] for p in profiles):
            return []
        if group_violation(profiles) or any(
            self._conflicts_with_meetup(user, start, end, exclude=plan["plan_id"]) for user in members
        ):
            return []
        for profile in profiles:
            if "availability_windows" not in profile:
                continue
            day_start = start.replace(hour=0, minute=0, second=0, microsecond=0)
            weekday = (start.weekday() + 1) % 7
            if not any(day == weekday and day_start + timedelta(minutes=lo) <= start
                       and end <= day_start + timedelta(minutes=hi)
                       for day, lo, hi in profile["availability_windows"]):
                return []
        records = self._current_venues()
        venues = self._fresh_venues(load_venues() if records is None else records, profiles, plan["activity"])
        return find_suitable_venues(
            plan["_candidate"], venues, slot=plan["_slot"], need_indoor=plan["_need_indoor"],
            need_step_free=plan["_need_step_free"] or any("step-free" in p.get("accessibility", ()) for p in profiles),
            limit=len(venues),
        )

    @staticmethod
    def _meetup_event_for(plan, user_id):
        event = plan.get("_confirmed_event")
        if plan["status"] != "confirmed" or not event or user_id not in _current_approvals(plan):
            return None
        return event

    @persisted(write=True)
    def respond(self, plan_id, user_id, choice, version, counter=None):
        if not isinstance(plan_id, str) or type(version) is not int:
            return {"status": "invalid", "reason": "invalid plan reference or version"}
        plan = self.plans.get(plan_id)
        if not plan or user_id not in plan["participants"] or plan["status"] == "cancelled":
            return {"status": "unknown", "reason": "plan unavailable"}
        if plan["status"] == "confirmed":
            return {"status": "closed", "reason": "plan already confirmed"}
        if self._past_cutoff(plan):
            if plan["status"] != "cancelled":
                plan["status"] = "cancelled"
                self._publish_plan_cards(plan)
            return {"status": "closed", "reason": "response deadline passed"}
        if version != plan["version"]:
            return {"status": "stale", "version": plan["version"], "reason": "review the latest plan"}
        if choice not in ("accept", "counter", "decline"):
            return {"status": "invalid", "reason": "choose accept, counter or decline"}
        if choice == "counter" and plan["_counter_rounds"] >= MAX_COUNTER_ROUNDS:
            return {"status": "closed", "reason": "counter limit reached"}
        if choice == "counter":
            checked = self._validate_counter(plan, counter)
            if checked is None:
                return {"status": "invalid", "reason": "counter falls outside the group's shared time or venue constraints"}
            start, end, venue = checked
            plan["start"], plan["end"] = start.isoformat(), end.isoformat()
            if venue["venue_id"] != plan["venue_id"]:
                plan.pop("suggested_activity", None)
            plan["venue_id"], plan["venue"] = venue["venue_id"], venue
            plan["round"] += 1
            plan["_counter_rounds"] += 1
            plan["version"] += 1
            plan["status"], plan["stage"] = "changed", "reveal"
            plan["approvals"], plan["responses"] = [], {}
            plan["_countered_by"] = [user_id]
            self.negotiations.setdefault(plan_id, []).append({"user_id": user_id, "counter": _safe_counter(counter)})
            self._emit("negotiation.step", {"plan_id": plan_id, "version": plan["version"],
                "round": plan["round"], "seq": self._next_negotiation_seq(plan_id), "actor": "member",
                "kind": "counter", "text": "A counterproposal is ready for the group.",
                "reason": "Every member must review this plan version.", "ts": self._timestamp()})
            self._publish_plan_cards(plan)
            return {"status": "ok", "version": plan["version"], "choice": "counter"}
        plan["responses"][user_id] = choice
        approved_versions = plan.setdefault("approved_versions", {})
        if choice == "accept":
            plan["approvals"] = sorted(set(plan["approvals"]) | {user_id})
            approved_versions[user_id] = plan["version"]
        else:
            plan["approvals"] = [u for u in plan["approvals"] if u != user_id]
            approved_versions.pop(user_id, None)
        self._emit("negotiation.step", {"plan_id": plan_id, "version": plan["version"],
            "round": plan["round"], "seq": self._next_negotiation_seq(plan_id), "actor": "member",
            "kind": "approve" if choice == "accept" else "decision",
            "text": "Response recorded.", "reason": "", "ts": self._timestamp()})
        if plan.get("_fresh_group"):
            result = self.solve_group(plan_id, actor_id=user_id)
            if result["status"] != "waiting":
                return {**result, "choice": choice}
        self._publish_plan_cards(plan)
        return {"status": "ok", "version": plan["version"], "choice": choice}

    @persisted(write=True)
    def solve_group(self, plan_id, *, actor_id=None):
        plan = self.plans.get(plan_id) if isinstance(plan_id, str) else None
        if not plan or (actor_id is not None and actor_id not in plan["participants"]):
            return {"status": "unknown", "reason": "plan unavailable"}
        if plan["status"] == "confirmed":
            return {"status": "confirmed", "version": plan["version"], "accepted_count": len(plan["approvals"])}
        if plan["status"] == "cancelled":
            return {"status": "cancelled", "version": plan["version"]}
        if self._past_cutoff(plan):
            plan["status"] = "cancelled"
            self._publish_plan_cards(plan)
            return {"status": "cancelled", "version": plan["version"], "reason": "response deadline passed"}
        # Only approvals for the currently displayed version count. Each accept
        # records the version it was given for, so an approval can never carry
        # over to a later version even if a code path forgets to clear it.
        approvals = _current_approvals(plan)
        if len(approvals) >= plan["quorum"]:
            if plan.get("_fresh_group"):
                allowed = self._fresh_plan_venues(plan, approvals, _meetup_time(plan["start"]),
                                                  _meetup_time(plan["end"]))
                venue = next((v for v in allowed if v["venue_id"] == plan["venue_id"]), None)
                if venue is None:
                    plan["status"] = "cancelled"
                    self._publish_plan_cards(plan)
                    return {"status": "cancelled", "version": plan["version"],
                            "reason": "the meetup no longer meets group or venue requirements"}
                plan["_confirmed_event"] = {
                    "event_id": "meetup_" + plan_id.removeprefix("plan_"),
                    "group_id": plan_id, "plan_id": plan_id, "version": plan["version"],
                    "activity": plan["activity"], "start": plan["start"], "end": plan["end"],
                    "venue": {key: venue[key] for key in ("venue_id", "name", "kind", "lat", "lon", "indoor")
                              if key in venue},
                }
            elif any(self._conflicts_with_meetup(
                user, _meetup_time(plan["start"]), _meetup_time(plan["end"]), fresh_only=True
            ) for user in approvals):
                plan["status"] = "cancelled"
                self._publish_plan_cards(plan)
                return {"status": "cancelled", "version": plan["version"], "reason": "a meetup time conflicts"}
            elif self.venue_loader and not any(
                v["venue_id"] == plan["venue_id"] and v.get("verified") is True
                and v.get("opening_hours_verified") is True and v.get("free") is True
                for v in self._current_venues()
            ):
                plan["status"] = "cancelled"
                self._publish_plan_cards(plan)
                return {"status": "cancelled", "version": plan["version"], "reason": "venue no longer verified"}
            plan["status"], plan["stage"] = "confirmed", "confirmed"
            self._emit("negotiation.settled", {"plan_id": plan_id, "version": plan["version"],
                "approvals": approvals, "rounds": plan["round"]})
            self._publish_plan_cards(plan)
            return {"status": "confirmed", "version": plan["version"], "accepted_count": len(approvals)}
        possible = len(plan["participants"]) - sum(v == "decline" for v in plan["responses"].values())
        if possible < plan["quorum"]:
            plan["status"] = "cancelled"
            self._publish_plan_cards(plan)
            return {"status": "cancelled", "version": plan["version"], "accepted_count": len(approvals)}
        return {"status": "waiting", "version": plan["version"], "accepted_count": len(approvals)}

    @persisted()
    def draft_member_counter(self, plan_id, user_id, version, request):
        """Return a private preview. Only an explicit, separate response changes the plan."""
        if not isinstance(plan_id, str) or type(version) is not int:
            return {"status": "invalid", "reason": "invalid plan reference or version"}
        plan = self.plans.get(plan_id)
        if not plan or user_id not in plan["participants"] or plan["status"] == "cancelled":
            return {"status": "unknown", "reason": "plan unavailable"}
        if plan["status"] == "confirmed" or self._past_cutoff(plan) or plan["_counter_rounds"] >= MAX_COUNTER_ROUNDS:
            return {"status": "closed", "reason": "counter proposals are closed"}
        if version != plan["version"]:
            return {"status": "stale", "version": plan["version"], "reason": "review the latest plan"}
        start, end = datetime.fromisoformat(plan["start"]), datetime.fromisoformat(plan["end"])
        proposed = _requested_start(request, start, end)
        if proposed is None or self._validate_counter(plan, {"start": proposed.isoformat()}) is None:
            return {"status": "invalid", "reason": "enter a later start within the meetup window, such as busy until 3 pm"}
        counter = {"start": proposed.isoformat()}
        reply = {"status": "draft", "plan_id": plan_id, "version": version, "counter": counter}
        if self.counter_writer:
            # The model sees only the proposed group time and public venue. The
            # original request, actor and private reason never leave this method.
            try:
                message = self.counter_writer({
                    "shared_time": [counter["start"], plan["end"]],
                    "public_venue": plan["venue"]["name"],
                })
                if message:
                    reply["message"] = message
            except Exception:
                self.log.append("Optional counter copy unavailable.")
        return reply

    def _validate_counter(self, plan, counter):
        counter = _safe_counter(counter)
        try:
            start = datetime.fromisoformat(counter["start"]) if "start" in counter else datetime.fromisoformat(plan["start"])
            end = datetime.fromisoformat(counter["end"]) if "end" in counter else datetime.fromisoformat(plan["end"])
        except (KeyError, ValueError):
            return None
        # A counter may narrow the originally offered interval but cannot extend it.
        if plan.get("_fresh_group"):
            try:
                start, end = _meetup_time(start.isoformat()), _meetup_time(end.isoformat())
                lower, upper = map(_meetup_time, plan["_original_window"])
            except (TypeError, ValueError):
                return None
            intent_windows = [[lower.isoformat(), upper.isoformat()]]
        else:
            intent_windows = [i["window"] for i in self.intents.values() if i.get("plan_id") == plan["plan_id"]]
        if not intent_windows:
            return None
        lower = max(datetime.fromisoformat(w[0]) for w in intent_windows)
        upper = min(datetime.fromisoformat(w[1]) for w in intent_windows)
        try:
            invalid_time = start < lower or end > upper or end <= start
        except TypeError:
            return None
        if invalid_time:
            return None
        if window_slot([start.isoformat(), end.isoformat()]) != plan.get("_slot"):
            return None
        venue_id = counter.get("venue_id", plan["venue_id"])
        previous_start = datetime.fromisoformat(plan["start"])
        previous_end = datetime.fromisoformat(plan["end"])
        if (venue_id, start, end) == (plan["venue_id"], previous_start, previous_end):
            return None
        if plan.get("_route_replanned"):
            # Preserve the route check. Narrowing the current time is allowed.
            if venue_id != plan["venue_id"] or start < previous_start or end > previous_end:
                return None
        allowed = (self._fresh_plan_venues(plan, plan["participants"], start, end) if plan.get("_fresh_group")
                   else find_suitable_venues(plan.get("_candidate"), self._current_venues(), slot=plan.get("_slot"),
                         need_indoor=plan.get("_need_indoor", False), need_step_free=plan.get("_need_step_free", False), limit=25))
        venue = next((v for v in allowed if v["venue_id"] == venue_id), None)
        return (start, end, venue) if venue else None

    @persisted(write=True)
    def route_affected(self, payload):
        """Apply an enRoute disruption as a new proposal version; require fresh approvals."""
        if not isinstance(payload, dict) or not self.event_validator or not self.event_validator(payload):
            return {"status": "invalid", "reason": "event is not authenticated by the host"}
        plan_id = payload.get("plan_id") or payload.get("trip_id")
        if not isinstance(plan_id, str):
            return {"status": "invalid", "reason": "invalid plan reference"}
        plan = self.plans.get(plan_id)
        if not plan or plan["status"] == "cancelled":
            return {"status": "unknown", "reason": "plan unavailable"}
        if self._past_cutoff(plan):
            if plan["status"] != "cancelled":
                plan["status"] = "cancelled"
                self._publish_plan_cards(plan)
            return {"status": "cancelled", "version": plan["version"], "reason": "response deadline passed"}
        severity = payload.get("severity")
        if severity not in ("low", "medium", "high"):
            return {"status": "invalid", "reason": "invalid severity"}
        cause = payload.get("cause")
        if cause not in ("city_change", "report"):
            return {"status": "invalid", "reason": "unsupported cause"}
        change_id = payload.get("change_id")
        report_id = payload.get("report_id")
        verification_id = payload.get("verification_id")
        refs = (change_id, report_id, verification_id)
        if any(ref is not None and (not isinstance(ref, str) or not ref.strip() or len(ref) > 128)
               for ref in refs):
            return {"status": "invalid", "reason": "invalid event reference"}
        if cause == "report" and not (report_id and verification_id):
            return {"status": "invalid", "reason": "verified report reference required"}
        change_key = ("change", change_id) if change_id else ("report", report_id, verification_id)
        identified_change = bool(change_id or (cause == "report" and report_id))
        seen = plan["_route_changes"]
        if identified_change and change_key in seen:
            return {"status": "duplicate", "version": plan["version"]}
        if self.route_departure_limit is None:
            return {"status": "route_unavailable", "reason": "host route check unavailable"}
        # Re-rank from the existing synthetic/aggregate candidate using the saved slot.
        # Public venue IDs and source fields come from our local catalogue, never event text.
        candidate = plan.get("_candidate")
        start = datetime.fromisoformat(plan["start"])
        end = datetime.fromisoformat(plan["end"])
        if plan.get("_fresh_group"):
            alternatives = self._fresh_plan_venues(plan, plan["participants"], start, end)
        else:
            alternatives = find_suitable_venues(candidate, self._current_venues(), slot=plan.get("_slot"),
                need_indoor=plan.get("_need_indoor", False),
                need_step_free=plan.get("_need_step_free", False), limit=25) if candidate else []
        end_zone = end.tzinfo or LOCAL_TIMEZONE
        alternative = None
        for venue in alternatives:
            if venue["venue_id"] == plan["venue_id"]:
                continue
            departure = self.route_departure_limit(plan_id, venue["venue_id"], payload)
            if not isinstance(departure, datetime) or departure.utcoffset() is None:
                continue
            cutoff = departure.astimezone(end_zone)
            if end.tzinfo is None:
                cutoff = cutoff.replace(tzinfo=None)
            if cutoff > start:
                alternative = venue
                break
        if not alternative:
            return {"status": "no_feasible_replan", "reason": "no alternate venue has a feasible checked route"}
        plan.pop("suggested_activity", None)
        plan["venue_id"] = alternative["venue_id"]
        plan["venue"] = alternative
        plan["end"] = min(end, cutoff).isoformat()
        plan["_route_replanned"] = True
        plan.pop("_confirmed_event", None)
        plan["version"] += 1
        plan["status"], plan["stage"] = "changed", "reveal"
        plan["approvals"] = []
        plan["responses"] = {}
        plan["_countered_by"] = []
        plan["quorum"] = len(plan["participants"])
        if identified_change:
            seen.add(change_key)
        plan["round"] += 1
        plan["checks"] = [{"type": "route_affected", "severity": severity,
            "change_id": change_id, "report_id": report_id,
            "verification_id": verification_id}]
        plan["_update_source"] = (self._report_source_line(report_id, verification_id)
                                  if cause == "report" else None)
        plan["change_summary"] = "A route change requires a new plan review."
        self._emit("negotiation.step", {"plan_id": plan_id, "version": plan["version"],
            "round": plan["round"], "seq": self._next_negotiation_seq(plan_id), "actor": "city",
            "kind": "disruption", "text": "A route change requires a new plan review.",
            "reason": "Re-planned after a route update.", "ts": self._timestamp()})
        self._publish_plan_cards(plan)
        return {"status": "changed", "version": plan["version"], "reason": "fresh approvals required"}

    def _report_source_line(self, report_id, verification_id):
        """One careful, display-only sentence about the checked report behind a re-plan.

        Built only from fixed templates and enumerated fields of the owner's record:
        the report's origin label, its kind, the verification result, the official
        source name (sanitised) and its as-of time. Free text such as the
        verification explanation, the claim or the reporter is never used. Any
        mismatch or failure returns None and the card keeps its generic reason.
        """
        if not self.report_lookup:
            return None
        try:
            found = self.report_lookup(report_id, verification_id)
        except Exception:
            return None
        if not isinstance(found, dict):
            return None
        report, check = found.get("report"), found.get("verification")
        if not isinstance(report, dict) or not isinstance(check, dict):
            return None
        if (report.get("report_id") != report_id or check.get("verification_id") != verification_id
                or check.get("report_id") != report_id):
            return None
        if report.get("state") != "verified" or check.get("result") != "verified":
            return None
        origin = report.get("origin")
        if report.get("replayed") is True:
            origin = "replayed"
        if origin not in ("replayed", "builder", "live"):
            return None
        kind = REPORT_KIND_WORDS.get(report.get("kind"), "report")
        line = f"Re-planned after a {origin} {kind}, checked as verified."
        stance = OFFICIAL_STANCE.get(check.get("official_status"))
        for source in check.get("sources") or ():
            if not isinstance(source, dict):
                continue
            name = _clean_source_name(source.get("name"))
            as_of = _as_of_label(source.get("as_of"))
            if name and as_of and stance:
                line += f" {name}, as of {as_of}: {stance}."
                break
        return line

    @persisted(write=True)
    def register_building_group(self, group_id, bin_name, members):
        """Host seeds the roster from its authenticated, invited group membership."""
        self.building_group_members[(group_id, bin_name)] = set(members)

    @persisted(write=True)
    def building_group_consent(self, group_id, bin_name, member, change):
        if change not in ("joined", "withdrawn"):
            return {"status": "invalid"}
        key = (group_id, bin_name)
        if member not in self.building_group_members.get(key, set()):
            return {"status": "unauthorized"}
        members = self.building_groups.setdefault(key, {})
        if members.get(member) == (change == "joined"):
            return {"status": "ok", "event": None}
        members[member] = change == "joined"
        event = self._emit("building_group.consent_changed", {"group_id": group_id,
            "bin": bin_name, "member": self._pseudonym(member), "change": change,
            "at": self._timestamp()})
        return {"status": "ok", "event": event}

    @persisted()
    def building_group_consents(self, bin_name, group_id=None):
        """Return pseudonyms and aggregate count only; never expose raw member IDs."""
        items = [(gid, member, joined) for (gid, bin_), group in self.building_groups.items()
                 if bin_ == bin_name and (group_id is None or gid == group_id)
                 for member, joined in group.items()]
        return {"bin": bin_name, "count": sum(1 for _, _, yes in items if yes),
                "members": sorted(self._pseudonym(member) for _, member, yes in items if yes)}

    def _pseudonym(self, member):
        digest = hmac.new(self.pseudonym_key, str(member).encode(), hashlib.sha256).hexdigest()[:16]
        return "member-" + digest

    def _plan_pseudonym(self, plan_id, member):
        scoped_member = f"{plan_id}\0{member}"
        digest = hmac.new(self.pseudonym_key, scoped_member.encode(), hashlib.sha256).hexdigest()[:16]
        return "member-" + digest

    @persisted()
    def list_matches(self, user_id):
        """Return this person's plans with private planner fields stripped."""
        return [self._public_plan(p, user_id) for _, p in sorted(self.plans.items()) if user_id in p["participants"]]

    @persisted()
    def list_meetup_events(self, user_id):
        """Return confirmed events for their accepted members only."""
        events = [event for plan in self.plans.values() if (event := self._meetup_event_for(plan, user_id))]
        return sorted(events, key=lambda event: (event["start"], event["event_id"]))

    def _public_plan(self, plan, user_id):
        hidden = {"approvals", "approved_versions", "responses", "round", "change_summary",
                  "_countered_by", "_counter_rounds"}
        public = {k: v for k, v in plan.items() if k not in hidden and not k.startswith("_")}
        statuses = {}
        my_status = "waiting"
        for member in plan["participants"]:
            response = plan["responses"].get(member)
            if member in plan["approvals"]:
                status = "accepted"
            elif response != "decline" and member in plan["_countered_by"]:
                status = "countering"
            else:
                # Do not identify who declined; everyone else sees "waiting".
                status = "waiting"
            pseudonym = self._plan_pseudonym(plan["plan_id"], member)
            statuses[pseudonym] = status
            if member == user_id:
                my_status = {"accept": "accepted", "decline": "declined", "counter": "countering"}.get(response, status)
        public["participants"] = sorted(statuses)
        public["member_status"] = statuses
        public["my_participant_id"] = self._plan_pseudonym(plan["plan_id"], user_id)
        public["my_status"] = my_status
        public["update_source"] = plan.get("_update_source")
        return public


_default_service = Service()


def configure_runtime(service):
    """Install host-configured service with authenticated event validation."""
    global _default_service
    if not isinstance(service, Service):
        raise TypeError("service must be a Service instance")
    _default_service = service


def post_intent(intent, *, actor_id=None):
    """Host passes authenticated identity out-of-band, never as tool input."""
    if not actor_id or not isinstance(intent, dict):
        return {"answer": None, "status": "unknown", "reason": "signed-in resident required"}
    trusted_intent = dict(intent)
    trusted_intent["user_id"] = actor_id
    return _default_service.post_intent(trusted_intent)


def list_matches(*, actor_id=None):
    if not actor_id:
        return []
    return _default_service.list_matches(actor_id)


def list_meetup_events(*, actor_id=None):
    if not actor_id:
        return []
    return _default_service.list_meetup_events(actor_id)


def respond(plan_id, choice, version, counter=None, *, actor_id=None):
    if not actor_id:
        return {"status": "unauthorized", "reason": "signed-in resident required"}
    return _default_service.respond(plan_id, actor_id, choice, version, counter)


def draft_member_counter(plan_id, version, request, *, actor_id=None):
    if not actor_id:
        return {"status": "unauthorized", "reason": "signed-in resident required"}
    return _default_service.draft_member_counter(plan_id, actor_id, version, request)


def solve_group(plan_id, *, actor_id=None):
    if not actor_id:
        return {"status": "unauthorized", "reason": "signed-in resident required"}
    return _default_service.solve_group(plan_id, actor_id=actor_id)


def building_group_consents(bin_name, *, authorized_group_id=None):
    if not authorized_group_id:
        return {"bin": bin_name, "count": 0, "members": []}
    return _default_service.building_group_consents(bin_name, authorized_group_id)


def building_group_consent(group_id, bin_name, change, *, actor_id=None):
    if not actor_id:
        return {"status": "unauthorized"}
    return _default_service.building_group_consent(group_id, bin_name, actor_id, change)


def _route_affected_handler(payload):
    return _default_service.route_affected(payload)


handlers = {"route.affected": _route_affected_handler}


def _current_approvals(plan):
    """Participants whose recorded approval is for the plan's current version."""
    versions = plan.get("approved_versions")
    current = set(plan["approvals"]) & set(plan["participants"])
    if versions is not None:  # plans saved before versioned approvals have none
        current = {u for u in current if versions.get(u) == plan["version"]}
    return sorted(current)


def _requested_start(request, start, end):
    if not isinstance(request, str) or len(request) > 48:
        return None
    match = re.fullmatch(r"(?:busy until|start at) (1[0-2]|[1-9])(?::([0-5][0-9]))?\s*(am|pm)?",
                         request.strip(), flags=re.IGNORECASE)
    if match is None:
        return None
    hour, minute, meridiem = match.groups()
    offsets = {"am": (0,), "pm": (12,)}.get((meridiem or "").lower(), (0, 12))
    local_start = start.astimezone(LOCAL_TIMEZONE) if start.tzinfo else start
    choices = [local_start.replace(hour=int(hour) % 12 + offset, minute=int(minute or 0),
                                   second=0, microsecond=0)
               for offset in offsets]
    within = [choice for choice in choices if start < choice < end]
    if len(within) != 1:
        return None
    return within[0].astimezone(start.tzinfo) if start.tzinfo else within[0]


def _safe_counter(counter):
    if not isinstance(counter, dict):
        return {}
    # Counters are proposals, never executable instructions. Restrict to bounded fields.
    out = {}
    for key in ("start", "end", "venue_id"):
        value = counter.get(key)
        if isinstance(value, str):
            out[key] = value[:160]
    return out
