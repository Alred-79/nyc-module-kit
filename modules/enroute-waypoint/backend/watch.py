"""Step-free subway trips that react to elevator outages: latest_departure, route_affected, watch_trip.

Two things block an elevator: an outage the MTA lists, and a rider report our check verified. A saved trip
never changes by itself. When it is hit, the watch publishes route.affected and stores a proposed re-plan;
the trip changes only when the person accepts it.
"""
import copy
import logging
import threading
import uuid
from datetime import datetime, timedelta

from . import mta, sandbox, timetable
from .elevator_check import VERIFIED, verify_elevator_out
from .mta import facts
from .reports import Reports

log = logging.getLogger(__name__)
REPORT_APPLIES = timedelta(hours=12)   # a verified report affects trips this soon, until report.expired
OK, HIGH = "ok", "high"                # Borough Buddy accepts low, medium or high; any blocked leg is high
CANDIDATE = {True: "candidate step-free route", False: "candidate route"}
NO_FEED = "The MTA outage feed is not available, so a step-free route can't be confirmed."


class BadPlace(ValueError):
    """A station we can't place. The message is safe to show."""


def parse_time(value, name="time"):
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
        return moment if moment.tzinfo else moment.replace(tzinfo=mta.NYC)
    except (AttributeError, ValueError):
        raise ValueError(f"{name} must be a date and time such as 2026-12-07T23:30:00-05:00") from None


def publish_to_bus(topic, payload):
    """The owner's bus when it exists (foundation/bus.py); otherwise the event is only kept locally."""
    try:
        from foundation import bus
    except ImportError:
        return
    bus.publish(topic, payload)


class Watch:
    def __init__(self, data=None, tables=None, clock=None, publish=publish_to_bus, run_check=sandbox.check_elevator):
        self.data = data or mta.MtaData()
        self.tables = tables or timetable.Timetables(self.data)
        self.clock = clock or self._clock
        self._publish, self._run_check = publish, run_check
        self.reports = Reports(self.clock)
        self.avoided = {}   # report_id: {"equipment_id", "verification_id", "since"}
        self.trips, self.events = {}, []
        self._lock = threading.RLock()

    def _clock(self):
        """Now. Saved data is replayed at the time it was saved, so it is never shown as current."""
        if self.data.saved:
            return datetime.fromisoformat(self.data.get("outages")["as_of"]) + timedelta(minutes=2)
        return mta.now_nyc()

    def publish(self, topic, payload):
        self.events.append({"topic": topic, "payload": payload})
        del self.events[:-100]
        try:
            self._publish(topic, payload)
        except Exception as problem:  # another module's handler must not undo our own change
            log.warning("publishing %s failed: %s", topic, type(problem).__name__)

    # -- shared pieces ----------------------------------------------------------------------------
    def _reply(self, answer, reason, evidence, status="ok", as_of=None):
        reply = {**facts.reply(answer, reason, evidence, as_of or mta.iso(self.clock())), "status": status}
        if reply["answer"] == facts.UNKNOWN and status == "ok":
            reply["status"] = "unknown"
        return reply

    def _stations(self):
        return timetable.Stations(self.data.get("stations")["rows"])

    def _blocks(self, ban=()):
        """(outages to avoid, feed as_of or None). Verified reports and `ban` count even without a feed."""
        now = self.clock()
        listed, as_of = self.data.outage_times(now)
        reported = [(a["equipment_id"], 0, (a["since"] + REPORT_APPLIES).timestamp()) for a in self.avoided.values()]
        return [*(listed or []), *reported, *((e, 0, float("inf")) for e in ban or ())], as_of

    @staticmethod
    def _place(stations, place, name):
        """{complex_id: walking seconds} for a station name, {"station_id"} or {"lat", "lon"}."""
        if isinstance(place, dict) and place.get("station_id"):
            wanted = str(place["station_id"])
            row = stations.by_stop.get(wanted)
            found = {row["complex_id"]: 0} if row else {
                r["complex_id"]: 0 for r in stations.by_stop.values() if r["complex_id"] == wanted}
            if not found:
                raise BadPlace(f"{name}: unknown station_id")
            return found
        if isinstance(place, dict):
            try:
                near = stations.near(float(place["lat"]), float(place.get("lon", place.get("lng"))))
            except (KeyError, TypeError, ValueError):
                raise BadPlace(f"{name} must be a station name, a station_id or lat and lon") from None
            if not near:
                raise BadPlace(f"{name}: no subway station within 800 m")
            return near
        found = stations.find(place)
        if not found:
            raise BadPlace(f"{name}: no subway station matches that name")
        if len(found) > 1:
            options = [f"{r['stop_name']} ({r['daytime_routes'].replace(' ', '/')})" for r in found.values()][:8]
            raise BadPlace(f"{name}: more than one station matches. Say which: " + "; ".join(options))
        return {next(iter(found)): 0}

    def _outage_facts(self, equipment_ids):
        out = []
        if self.data.get("outages"):
            for row in self.data.get("outages")["rows"]:
                if row.get("equipment") in equipment_ids:
                    out.append(self.data.fact("elevator_outage", {"elevator": row["equipment"]}, row, "outages"))
        for report_id, a in self.avoided.items():
            if a["equipment_id"] in equipment_ids:
                out.append({"kind": "elevator_report", "place": {"elevator": a["equipment_id"]},
                            "value": {"report_id": report_id, "verification_id": a["verification_id"],
                                      "official_status": a["official_status"]},
                            "source": "reports", "valid_from": None, "valid_to": None,
                            "known_at": mta.iso(a["since"]), "fetched_at": mta.iso(a["since"]), "raw_hash": None})
        return out

    # -- functions other modules call ---------------------------------------------------------------
    def latest_departure(self, origin, destination, *, arrive_by, step_free=False, ban=None):
        """The latest time to leave origin and still reach destination by arrive_by, on the MTA timetable.

        ban: elevator equipment ids to avoid as well. The answer is {leave_at, arrive_at, legs, label}."""
        arrive_by = parse_time(arrive_by, "arrive_by")
        stations = self._stations()
        start, end = self._place(stations, origin, "origin"), self._place(stations, destination, "destination")
        if set(start) & set(end):
            raise BadPlace("origin and destination are the same station")
        blocks, feed_as_of = self._blocks(ban)
        if step_free and feed_as_of is None:
            return self._reply(None, NO_FEED, [], "stale")
        day = arrive_by.astimezone(mta.NYC).date()
        days, table_as_of, problem = [], None, None
        for d in (day - timedelta(days=1), day):
            try:
                rows, table_as_of = self.tables.day(d)
                noon = datetime(d.year, d.month, d.day, 12, tzinfo=mta.NYC)
                days.append((datetime.fromtimestamp(noon.timestamp() - 12 * 3600, mta.NYC), rows))
            except timetable.TimetableUnavailable as error:
                problem = str(error)
        # With one day missing the live answer could be wrong. The saved evening is only ever too early.
        if not days or (problem and not self.data.saved):
            return self._reply(None, f"No latest departure: {problem}.", [], "unknown")
        allows = timetable.StepFree(stations, self.data.elevators(), blocks).allows if step_free else \
            (lambda platform, when: True)
        found = timetable.latest(days, stations, start, end, arrive_by, allows)
        if found is None:
            return self._reply(None, f"No {CANDIDATE[bool(step_free)]} gets there by then in the timetable. "
                                     "That does not mean there is no other way.", [], "unknown")
        if datetime.fromisoformat(found["leave_at"]) < self.clock():
            return self._reply(None, f"The last {CANDIDATE[bool(step_free)]} that gets there by then has left.",
                               [], "unknown")
        found["label"] = CANDIDATE[bool(step_free)]
        evidence = [facts.fact("scheduled_train", {"station": leg["from_stop"]}, leg,
                               {"source": timetable.SOURCE, "first_seen": table_as_of, "fetched_at": table_as_of,
                                "raw_hash": None}) for leg in found["legs"]]
        reason = f"MTA timetable as of {table_as_of[11:16]}"
        if step_free:
            reason += f"; elevator outages as of {feed_as_of[11:16]}. Candidate route: check the signs at the station"
        return self._reply(found, reason + ".", evidence, as_of=min(filter(None, (table_as_of, feed_as_of))))

    def route_affected(self, plan):
        """Does an elevator outage or verified report hit this plan? {affected, severity, legs, change_ids, why}"""
        legs = [x for x in (plan.get("legs") or []) if isinstance(x, dict) and x.get("from_stop") and x.get("to_stop")] \
            if isinstance(plan, dict) else []
        if not legs:
            return self._reply(None, "The plan has no subway legs to check.", [], "unknown")
        if not plan.get("step_free"):
            why = "This trip does not need elevators."
            return self._reply({"affected": False, "severity": OK, "legs": [], "change_ids": [], "why": why}, why, legs)
        blocks, as_of = self._blocks()
        rules = timetable.StepFree(self._stations(), self.data.elevators(), blocks)
        hit, elevators = [], set()
        for i, leg in enumerate(legs):
            found = rules.blocking(leg["from_stop"], parse_time(leg.get("depart"), "depart").timestamp()) | \
                rules.blocking(leg["to_stop"], parse_time(leg.get("arrive"), "arrive").timestamp())
            if found:
                hit.append(i)
                elevators |= found
        if not hit:
            if as_of is None:
                return self._reply(None, NO_FEED, [], "stale")
            why = f"No listed outage or verified report touches this trip, as of {as_of[11:16]}."
            return self._reply({"affected": False, "severity": OK, "legs": [], "change_ids": [], "why": why}, why,
                               [self.data.fact("elevator_outages_checked", {}, {"rows": len(blocks)}, "outages")])
        names = self.data.elevators()
        feed = self.data.get("outages") or {"rows": []}
        listed = {row.get("equipment"): row.get("outagedate") for row in feed["rows"]}
        change_ids = [f"nyct_ene:{e}:{mta.mta_time(listed[e])}" for e in sorted(elevators) if e in listed]
        why = "; ".join(f"Elevator {e} at {names[e]['station']} ({names[e]['serving']}) is "
                        + ("listed as out by the MTA" if e in listed else "out according to a checked rider report")
                        for e in sorted(elevators))
        answer = {"affected": True, "severity": HIGH, "legs": hit, "change_ids": change_ids, "why": why,
                  "elevators": sorted(elevators),
                  "report_ids": [r for r, a in self.avoided.items() if a["equipment_id"] in elevators]}
        return self._reply(answer, why, self._outage_facts(elevators))

    def watch_trip(self, trip, owner=None):
        """Save a trip {origin, destination, arrive_by, step_free} at its latest departure, and watch it."""
        reply = self.latest_departure(trip["origin"], trip["destination"], arrive_by=trip["arrive_by"],
                                      step_free=bool(trip.get("step_free")))
        if reply["answer"] == facts.UNKNOWN:
            return reply
        with self._lock:
            trip_id = "trip-" + uuid.uuid4().hex[:12]
            found = reply["answer"]
            self.trips[trip_id] = {
                "plan_id": trip_id, "trip_id": trip_id, "kind": "trip", "version": 1, "participants": [],
                "origin": trip["origin"], "destination": trip["destination"],
                "arrive_by": mta.iso(parse_time(trip["arrive_by"])), "step_free": bool(trip.get("step_free")),
                "profile": "wheelchair" if trip.get("step_free") else "standard",
                "start": found["leave_at"], "end": found["arrive_at"], "legs": found["legs"], "label": found["label"],
                "status": "confirmed", "state": "on_track", "checks": [], "replan": None,
                "replayed_data": self.data.saved, "_owner": owner, "_told": set()}
            return {**reply, "answer": self.view(trip_id)}

    def view(self, trip_id):
        """A saved trip without our private fields. KeyError if unknown."""
        with self._lock:
            return copy.deepcopy({k: v for k, v in self.trips[trip_id].items() if not k.startswith("_")})

    def trips_of(self, owner):
        with self._lock:
            return [self.view(t) for t, trip in self.trips.items() if owner and trip["_owner"] == owner]

    # -- events ---------------------------------------------------------------------------------------
    def on_report_verified(self, payload):
        """report.verified: avoid the elevator and re-check saved trips. Safe to call twice."""
        key = payload.get("subject_key") or {}
        if payload.get("kind") != "elevator_out" or key.get("type") != "station_equipment_id" \
                or not payload.get("report_id") or not payload.get("verification_id") \
                or key.get("value") not in self.data.elevators():
            return
        with self._lock:
            if payload["report_id"] in self.avoided:
                return
            self.avoided[payload["report_id"]] = {
                "equipment_id": key["value"], "verification_id": payload["verification_id"],
                "official_status": payload.get("official_status"), "since": self.clock()}
            self.recheck()

    def on_report_expired(self, payload):
        """report.expired: stop avoiding the elevator, unless another verified report still names it."""
        with self._lock:
            if self.avoided.pop(payload.get("report_id"), None):
                self.recheck(relaxed=True)

    def recheck(self, relaxed=False):
        """Re-check saved trips that have not started. Also the 5-minute job, for outages the MTA adds."""
        with self._lock:
            for trip in self.trips.values():
                if datetime.fromisoformat(trip["start"]) > self.clock():
                    self._recheck(trip, relaxed)

    def _recheck(self, trip, relaxed):
        reply = self.route_affected(trip)
        found = reply["answer"]
        if found == facts.UNKNOWN:
            trip["state"] = "not_checked"
            trip["checks"] = [{"source_id": "nyct_ene", "status": "warn", "as_of": None, "note": reply["reason"]}]
            return
        trip["checks"] = [{"source_id": "nyct_ene", "status": "block" if found["affected"] else "ok",
                           "as_of": reply["as_of"], "note": found["why"]}]
        if found["affected"]:
            trip["state"] = "at_risk"
            if set(found["elevators"]) <= trip["_told"]:
                return  # already told, and they may have said no
            trip["_told"] |= set(found["elevators"])
            self._propose(trip, found["why"])
            event = {"plan_id": trip["plan_id"], "trip_id": trip["trip_id"], "change": found["why"],
                     "severity": found["severity"], "cause": "city_change"}
            if found["report_ids"]:
                report_id = found["report_ids"][-1]
                event.update(cause="report", report_id=report_id,
                             verification_id=self.avoided[report_id]["verification_id"])
            else:
                event["change_id"] = found["change_ids"][0]
            self.publish("route.affected", event)
            return
        trip["state"] = "on_track"
        if trip["replan"] or relaxed:
            trip["replan"] = None
            trip["_told"].clear()
            if trip["version"] > 1:
                self._propose(trip, "The elevator report no longer counts.", only_if_later=True)

    def _propose(self, trip, why, only_if_later=False):
        reply = self.latest_departure(trip["origin"], trip["destination"], arrive_by=trip["arrive_by"],
                                      step_free=trip["step_free"])
        found = reply["answer"]
        if found == facts.UNKNOWN:
            if not only_if_later:
                trip["replan"] = {"proposal_id": None, "why": why, "found": False, "note": reply["reason"]}
            return
        if only_if_later and found["leave_at"] <= trip["start"]:
            return
        trip["replan"] = {"proposal_id": "plan-" + uuid.uuid4().hex[:8], "why": why, "found": True,
                          "version": trip["version"] + 1, "start": found["leave_at"], "end": found["arrive_at"],
                          "legs": found["legs"], "label": found["label"], "note": reply["reason"]}

    def decide(self, trip_id, proposal_id, accept):
        """The person's answer to a proposed re-plan. The only place a saved trip changes."""
        with self._lock:
            trip = self.trips[trip_id]
            plan = trip["replan"]
            if not plan or not plan["found"] or plan["proposal_id"] != proposal_id:
                raise KeyError(proposal_id)
            if accept:
                trip.update(version=plan["version"], start=plan["start"], end=plan["end"], legs=plan["legs"],
                            label=plan["label"], state="on_track", replan=None)
            else:
                trip["replan"] = None
            return self.view(trip_id)

    # -- reports (local stand-in for the owner's harness) ------------------------------------------------
    def report_elevator(self, equipment_id, *, observed_at=None, channel="text", reporter, **fields):
        """Submit a report, check it and act on it. Returns {report, verification, sandbox}."""
        with self._lock:
            self.expire_reports()
            report = self.reports.submit({"type": "station_equipment_id", "value": equipment_id},
                                         observed_at=observed_at or self.clock(), channel=channel,
                                         reporter=reporter, **fields)
            report["state"] = "checking"
            others = [copy.deepcopy(r) for r in self.reports.query(equipment_id) if r is not report]
            frozen = copy.deepcopy(report)
            inputs = self.data.check_inputs(equipment_id, self.clock(), others)
        # Not under the lock: a sandbox can take many seconds.
        verification, how = self.run_check(frozen, inputs)
        with self._lock:
            self.reports.settle(report, verification)
            if verification["result"] == VERIFIED:
                self.on_report_verified({
                    "report_id": report["report_id"], "kind": report["kind"], "subject_key": report["subject_key"],
                    "verification_id": verification["verification_id"], "check_id": verification["check_id"],
                    "official_status": verification["official_status"], "score": verification["score"]})
            return {"report": copy.deepcopy(report), "verification": verification, "sandbox": how}

    def run_check(self, report, inputs):
        """(Verification, how it ran). The check is our own pure code, so without a sandbox it runs here."""
        try:
            verification = self._run_check(report, inputs)
            return verification, {"used": True, "note": "Checked in an E2B sandbox with the internet off."}
        except (sandbox.SandboxUnavailable, sandbox.SandboxFailed) as problem:
            return verify_elevator_out(report, inputs), {"used": False, "note": f"{problem}. Checked on our server instead."}

    def expire_reports(self):
        with self._lock:
            for report in self.reports.expire():
                self.on_report_expired({"report_id": report["report_id"], "kind": report["kind"],
                                        "subject_key": report["subject_key"]})

    def elevator_status(self, station):
        """What the MTA feed and riders say about a station's elevators. It never says one is working."""
        self.expire_reports()
        rows = self.data.find_elevators(station)
        if not rows:
            return self._reply(None, "No elevator in the MTA list matches that station name. "
                                     "That does not mean the station is accessible or not.", [], "unknown")
        feed = self.data.get("outages")
        now, out = self.clock(), []
        for row in rows:
            equipment_id = row["equipmentno"]
            mta_rows = [o["row"] for o in (self.data.outages_for(equipment_id, feed) if feed else [])
                        if not o["planned"] or (o["starts_at"] and o["returns_at"]
                                                and parse_time(o["starts_at"]) <= now <= parse_time(o["returns_at"]))]
            says = "unknown: the MTA feed is not available" if feed is None else \
                f"{'out' if mta_rows else 'no outage listed'}, as of {feed['as_of'][11:16]}"
            reports = [{"report_id": r["report_id"], "state": r["state"], "seen": r["observed_at"],
                        "label": f"{r['origin']} report, {r['observed_at'][11:16]}"}
                       for r in self.reports.query(equipment_id) if r["state"] not in ("expired", "flagged")]
            out.append({"equipment_id": equipment_id, "station": row["station"], "serving": row["serving"],
                        "lines": row.get("linesservedbyelevator"), "mta": says, "mta_rows": mta_rows,
                        "reports": reports, "alternative_from_mta": row.get("alternativeroute") if mta_rows else None})
        evidence = self._outage_facts({r["equipment_id"] for r in out}) or [
            self.data.fact("elevator_list", {"station": rows[0].get("stationcomplexid")}, rows[0]["station"], "equipment")]
        return self._reply(out, "The MTA feed lists outages only. No outage listed does not prove an elevator works.",
                           evidence, as_of=feed["as_of"] if feed else None, status="ok" if feed else "stale")


_shared = None
_shared_lock = threading.Lock()


def shared():
    """The one Watch used by the API, the agent and service.py."""
    global _shared
    with _shared_lock:
        if _shared is None:
            _shared = Watch()
        return _shared
