"""Deterministic Borough Buddy coordination and consent service.

Matching, quorum, re-planning, and consent are plain code. Optional model
adapters are kept separate and can only draft text; they cannot change plans.
"""
from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import re
import secrets
from zoneinfo import ZoneInfo

from matching import PARTS, find_candidate_groups
from venues import find_suitable_venues

MIN_OPTED_IN = 15
MAX_COUNTER_ROUNDS = 3
LOCAL_TIMEZONE = ZoneInfo("America/New_York")


def window_slot(window):
    start = datetime.fromisoformat(window[0])
    day = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")[start.weekday()]
    part = PARTS[0] if start.hour < 12 else PARTS[1] if start.hour < 17 else PARTS[2]
    return f"{day}-{part}"


class Service:
    def __init__(self, venues=None, demo_circle_id=None, event_validator=None, event_sink=None,
                 clock=None, pseudonym_key=None, route_departure_limit=None, counter_writer=None):
        self.profiles = {}
        self.intents = {}
        self.plans = {}
        self.log = []
        self.events = []
        self.venues = venues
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

    def _emit(self, name, payload):
        event = {"name": name, **payload}
        self.events.append(event)
        if self.event_sink:
            self.event_sink(name, payload)
        return event

    def _timestamp(self):
        return self.clock().astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    def _past_cutoff(self, plan):
        deadline = datetime.fromisoformat(plan["respond_by"])
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        return self.clock().astimezone(timezone.utc) >= deadline.astimezone(timezone.utc)

    def register_profile(self, profile):
        self.profiles[profile["id"]] = profile

    def post_intent(self, intent):
        user = intent.get("user_id")
        if user not in self.profiles:
            return {"answer": None, "status": "unknown", "reason": "sign up first"}
        if not self.profiles[user].get("opted_in"):
            return {"answer": None, "status": "unknown", "reason": "opt in to groups first"}
        if intent["intent_id"] in self.intents:
            old = self.intents[intent["intent_id"]]
            if old["user_id"] == user and old == intent:
                return {"answer": intent["intent_id"], "status": "ok", "reason": "we'll look for a group"}
            return {"answer": None, "status": "conflict", "reason": "intent id already used"}
        self.intents[intent["intent_id"]] = dict(intent)
        return {"answer": intent["intent_id"], "status": "ok", "reason": "we'll look for a group"}

    def form_groups(self):
        buckets = {}
        for intent in sorted(self.intents.values(), key=lambda i: i["intent_id"]):
            if intent.get("plan_id"):
                continue
            key = (intent["activity"], intent["area"], window_slot(intent["window"]), intent.get("circle_id"))
            buckets.setdefault(key, []).append(intent)
        new = []
        for (activity, area, slot, circle), intents in sorted(buckets.items(), key=lambda kv: str(kv[0])):
            users = sorted({i["user_id"] for i in intents})
            demo_circle = bool(circle and circle == self.demo_circle_id and len(users) == 4)
            if demo_circle:
                self.log.append(f"{activity}/{area}/{slot}: demo circle {circle}, exempt from the {MIN_OPTED_IN}-person rule")
            elif len(users) < MIN_OPTED_IN:
                self.log.append(f"{activity}/{area}/{slot}: {len(users)} of {MIN_OPTED_IN} opted in, no group yet")
                continue
            people = [dict(self.profiles[u], availability=[slot], interests=sorted(set(self.profiles[u]["interests"]) | {activity}))
                      for u in users if slot in self.profiles[u].get("availability", ()) or demo_circle]
            by_user = {i["user_id"]: i for i in intents}
            for group in find_candidate_groups(people):
                ids = group["member_ids"]
                constraints = [by_user[u].get("constraints", {}) for u in ids]
                picks = find_suitable_venues(group, self.venues, slot=slot,
                    need_indoor=any(c.get("indoor") for c in constraints),
                    need_step_free=any(c.get("step_free") for c in constraints), limit=1)
                if not picks:
                    self.log.append(f"{group['candidate_id']}: no eligible free venue open {slot} nearby")
                    continue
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
                plan_id = "plan_" + group["candidate_id"][3:]
                plan = {"plan_id": plan_id, "kind": "meetup", "version": 1,
                    "participants": ids, "venue_id": picks[0]["venue_id"],
                    "start": common_start.isoformat(), "end": common_end.isoformat(), "legs": None,
                    "checks": [], "status": "proposed", "stage": "invite",
                    "quorum": min(4, len(ids)),
                    "respond_by": (common_start - timedelta(hours=48)).isoformat(),
                    "activity": activity,
                    "venue": picks[0], "why": group["activity_tags"],
                    "approvals": [], "responses": {}, "round": 0,
                    "_candidate": group, "_slot": slot,
                    "_need_indoor": any(c.get("indoor") for c in constraints),
                    "_need_step_free": any(c.get("step_free") for c in constraints),
                    "_countered_by": [], "_counter_rounds": 0, "_route_changes": set()}
                self.plans[plan_id] = plan
                for u in ids:
                    by_user[u]["plan_id"] = plan_id
                new.append(plan)
                self._emit("negotiation.step", {"plan_id": plan_id, "version": 1, "round": 0,
                    "seq": len(self.events) + 1, "actor": "solver", "kind": "propose", "text": "A meetup was proposed.",
                    "reason": "Shared activity, time and public venue.", "ts": self._timestamp()})
        return new

    def respond(self, plan_id, user_id, choice, version, counter=None):
        if not isinstance(plan_id, str) or type(version) is not int:
            return {"status": "invalid", "reason": "invalid plan reference or version"}
        plan = self.plans.get(plan_id)
        if not plan or user_id not in plan["participants"] or plan["status"] == "cancelled":
            return {"status": "unknown", "reason": "plan unavailable"}
        if plan["status"] == "confirmed":
            return {"status": "closed", "reason": "plan already confirmed"}
        if self._past_cutoff(plan):
            plan["status"] = "cancelled"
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
            plan["venue_id"], plan["venue"] = venue["venue_id"], venue
            plan["round"] += 1
            plan["_counter_rounds"] += 1
            plan["version"] += 1
            plan["status"], plan["stage"] = "changed", "reveal"
            plan["approvals"], plan["responses"] = [], {}
            plan["_countered_by"] = [user_id]
            self.negotiations.setdefault(plan_id, []).append({"user_id": user_id, "counter": _safe_counter(counter)})
            self._emit("negotiation.step", {"plan_id": plan_id, "version": plan["version"],
                "round": plan["round"], "seq": len(self.events) + 1, "actor": "member",
                "kind": "counter", "text": "A counterproposal is ready for the group.",
                "reason": "Every member must review this plan version.", "ts": self._timestamp()})
            return {"status": "ok", "version": plan["version"], "choice": "counter"}
        plan["responses"][user_id] = choice
        if choice == "accept":
            plan["approvals"] = sorted(set(plan["approvals"]) | {user_id})
        else:
            plan["approvals"] = [u for u in plan["approvals"] if u != user_id]
        self._emit("negotiation.step", {"plan_id": plan_id, "version": plan["version"],
            "round": plan["round"], "seq": len(self.events) + 1, "actor": "member",
            "kind": "approve" if choice == "accept" else "decision",
            "text": "Response recorded.", "reason": "", "ts": self._timestamp()})
        return {"status": "ok", "version": plan["version"], "choice": choice}

    def solve_group(self, plan_id):
        plan = self.plans.get(plan_id)
        if not plan:
            return {"status": "unknown", "reason": "plan unavailable"}
        if plan["status"] == "confirmed":
            return {"status": "confirmed", "version": plan["version"], "approvals": list(plan["approvals"])}
        if plan["status"] == "cancelled":
            return {"status": "cancelled", "version": plan["version"]}
        if self._past_cutoff(plan):
            plan["status"] = "cancelled"
            return {"status": "cancelled", "version": plan["version"], "reason": "response deadline passed"}
        # Only approvals for the currently displayed version count.
        approvals = sorted(set(plan["approvals"]) & set(plan["participants"]))
        if len(approvals) >= plan["quorum"]:
            plan["status"], plan["stage"] = "confirmed", "confirmed"
            self._emit("negotiation.settled", {"plan_id": plan_id, "version": plan["version"],
                "approvals": approvals, "rounds": plan["round"]})
            return {"status": "confirmed", "version": plan["version"], "approvals": approvals}
        possible = len(plan["participants"]) - sum(v == "decline" for v in plan["responses"].values())
        if possible < plan["quorum"]:
            plan["status"] = "cancelled"
            return {"status": "cancelled", "version": plan["version"], "approvals": approvals}
        return {"status": "waiting", "version": plan["version"], "approvals": approvals}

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
            reply["message"] = self.counter_writer({
                "shared_time": [counter["start"], plan["end"]],
                "public_venue": plan["venue"]["name"],
            })
        return reply

    def _validate_counter(self, plan, counter):
        counter = _safe_counter(counter)
        try:
            start = datetime.fromisoformat(counter["start"]) if "start" in counter else datetime.fromisoformat(plan["start"])
            end = datetime.fromisoformat(counter["end"]) if "end" in counter else datetime.fromisoformat(plan["end"])
        except (KeyError, ValueError):
            return None
        # A counter may narrow the originally offered interval but cannot extend it.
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
        allowed = find_suitable_venues(plan.get("_candidate"), self.venues, slot=plan.get("_slot"),
            need_indoor=plan.get("_need_indoor", False), need_step_free=plan.get("_need_step_free", False), limit=25)
        venue = next((v for v in allowed if v["venue_id"] == venue_id), None)
        return (start, end, venue) if venue else None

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
            plan["status"] = "cancelled"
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
        alternatives = find_suitable_venues(candidate, self.venues, slot=plan.get("_slot"),
            need_indoor=plan.get("_need_indoor", False),
            need_step_free=plan.get("_need_step_free", False), limit=25) if candidate else []
        start = datetime.fromisoformat(plan["start"])
        end = datetime.fromisoformat(plan["end"])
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
        plan["venue_id"] = alternative["venue_id"]
        plan["venue"] = alternative
        plan["end"] = min(end, cutoff).isoformat()
        plan["_route_replanned"] = True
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
        plan["change_summary"] = "A route change requires a new plan review."
        self._emit("negotiation.step", {"plan_id": plan_id, "version": plan["version"],
            "round": plan["round"], "seq": len(self.events) + 1, "actor": "city",
            "kind": "disruption", "text": "A route change requires a new plan review.",
            "reason": "Re-planned after a route update.", "ts": self._timestamp()})
        return {"status": "changed", "version": plan["version"], "reason": "fresh approvals required"}

    def register_building_group(self, group_id, bin_name, members):
        """Host seeds the roster from its authenticated, invited group membership."""
        self.building_group_members[(group_id, bin_name)] = set(members)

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

    def list_matches(self, user_id):
        """Return this person's plans with private planner fields stripped."""
        return [_public_plan(p) for _, p in sorted(self.plans.items()) if user_id in p["participants"]]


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


def respond(plan_id, choice, version, counter=None, *, actor_id=None):
    if not actor_id:
        return {"status": "unauthorized", "reason": "signed-in resident required"}
    return _default_service.respond(plan_id, actor_id, choice, version, counter)


def draft_member_counter(plan_id, version, request, *, actor_id=None):
    if not actor_id:
        return {"status": "unauthorized", "reason": "signed-in resident required"}
    return _default_service.draft_member_counter(plan_id, actor_id, version, request)


def solve_group(plan_id):
    return _default_service.solve_group(plan_id)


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


def _public_plan(plan):
    hidden = {"approvals", "responses", "round", "change_summary", "_countered_by", "_counter_rounds"}
    public = {k: v for k, v in plan.items() if k not in hidden and not k.startswith("_")}
    statuses = dict.fromkeys(plan["participants"], "waiting")
    if plan["status"] == "changed":
        statuses.update(dict.fromkeys(plan["_countered_by"], "countering"))
    for member, response in plan["responses"].items():
        if response == "decline":
            statuses[member] = "declined"
    statuses.update(dict.fromkeys(plan["approvals"], "accepted"))
    public["member_status"] = statuses
    return public
