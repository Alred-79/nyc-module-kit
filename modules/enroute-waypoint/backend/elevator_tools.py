"""Elevator and subway tools for the chat agent. Thin wrappers over backend/watch.py.

Each result is also recorded, and fact_lines() turns it into the sentences the person reads: the model
decides what to look up, but report results and train times are written by code.
"""
import functools
import hashlib
from datetime import datetime, timedelta
from typing import Optional

from .mta import words
from .reports import ReportRefused

MAX_LISTED = 8


def session_reporter(session_id):
    """A pseudonym for one app session. The session id itself never leaves the server."""
    return "session-" + hashlib.sha256(session_id.encode()).hexdigest()[:16]


RESULTS = {"verified": "checked and verified", "contradicted": "contradicted by other riders",
           "unverifiable": "not confirmed"}


def _plan_line(plan, arrive_by=None):
    rides = ", then ".join(f"{x['route']} from {x['from']} at {x['depart'][11:16]} to {x['to']}" for x in plan["legs"])
    leave, arrive = plan.get("leave_at") or plan["start"], plan.get("arrive_at") or plan["end"]
    by = f" (you need to be there by {datetime.fromisoformat(arrive_by):%H:%M on %a %b %-d})" if arrive_by else ""
    return f"Leave by {leave[11:16]} to arrive at {arrive[11:16]}{by}. {plan['label'].capitalize()}: {rides}."


def _status_lines(found):
    if not isinstance(found["answer"], list):
        return [found["reason"]]
    lines = []
    for key in dict.fromkeys(tuple(words(e["station"])) for e in found["answer"]):
        here = [e for e in found["answer"] if tuple(words(e["station"])) == key]
        station = here[-1]["station"]
        by_status = {}
        for e in here:
            by_status.setdefault(e["mta"], []).append(e["equipment_id"])
        lines.append(f"Elevators at {station}, MTA feed: "
                     + "; ".join(f"{', '.join(ids)} {status}" for status, ids in by_status.items()) + ".")
        lines += [f"{e['equipment_id']}: {r['label']}, {RESULTS.get(r['state'], r['state'])}."
                  for e in here for r in e.get("reports", ())]
    return [*lines, found["reason"]]


def fact_lines(results):
    """Sentences for one turn's recorded results: [(tool name, arguments, result)]."""
    lines = []
    for name, args, found in results:
        if "error" in found or "choose_one" in found:
            continue  # the model asks the person
        if name == "verify_elevator_out":
            lines.append(f"Your report that elevator {found['equipment_id']} at {found['station']} is out: "
                         f"{RESULTS[found['result']]}. {found['explanation']}")
        elif name == "elevator_status":
            lines += _status_lines(found)
        elif name == "route_affected":
            for trip in found["trips"]:
                lines.append(f"Your saved trip leaves by {trip['start'][11:16]}. "
                             + " ".join(check["note"] for check in trip["checks"]))
                plan = trip["replan"]
                if plan and plan["found"]:
                    lines.append("A new plan is waiting for your answer. " + _plan_line(plan))
                elif plan:
                    lines.append(plan["note"])
            if not found["trips"]:
                lines.append("You have no saved subway trips.")
        elif isinstance(found["answer"], dict):
            lines.append(("Saved, and I'm watching it for elevator outages. " if name == "watch_trip" else "")
                         + _plan_line(found["answer"], args["arrive_by"]))
        else:
            lines.append(found["reason"])
    return list(dict.fromkeys(lines))


def agent_tools(watch, session_id, record=lambda name, args, result: None):
    def recorded(tool):
        @functools.wraps(tool)
        def wrapper(*args, **kwargs):
            result = tool(*args, **kwargs)
            names = tool.__code__.co_varnames
            record(tool.__name__, {**dict(zip(names, args)), **kwargs}, result)
            return result
        return wrapper

    def slim(reply):
        """Evidence rows are for other modules; the model needs the answer and where it came from."""
        return {k: v for k, v in reply.items() if k != "evidence"}

    def elevator_status(station: str) -> dict:
        """Elevators at a subway station: outages the MTA lists now and checked rider reports.
        The MTA lists outages only, so "no outage listed" does not mean an elevator is working."""
        reply = slim(watch.elevator_status(station))
        if isinstance(reply["answer"], list):
            reply["answer"] = [{k: v for k, v in e.items() if v and k != "mta_rows"}
                               for e in reply["answer"][:MAX_LISTED]]
        return reply

    def verify_elevator_out(station: str, equipment_id: Optional[str] = None, minutes_ago: int = 0) -> dict:
        """Report a subway elevator the user says they saw out of service, and check the report against MTA
        data and other riders. Use only when the user saw it themselves, never to ask about an elevator.
        equipment_id looks like EL708; without it, a station with several elevators returns choices to
        ask the user about. The result is verified, contradicted or unverifiable (not enough data)."""
        rows = watch.data.find_elevators(station)
        if equipment_id:
            wanted = equipment_id.strip().upper()
            rows = [r for r in rows if r["equipmentno"] == wanted]
        if not rows:
            return {"error": "no such elevator at that station in the MTA list"}
        if len(rows) > 1:
            return {"choose_one": [{"equipment_id": r["equipmentno"], "station": r["station"],
                                    "serving": r["serving"]} for r in rows]}
        try:
            done = watch.report_elevator(rows[0]["equipmentno"], channel="text", reporter=session_reporter(session_id),
                                         observed_at=watch.clock() - timedelta(minutes=max(0, minutes_ago)))
        except (ReportRefused, OverflowError) as problem:
            return {"error": str(problem)}
        check = done["verification"]
        return {"equipment_id": rows[0]["equipmentno"], "station": rows[0]["station"], "result": check["result"],
                "official_status": check["official_status"], "explanation": check["explanation"],
                "checked_with": done["sandbox"]["note"]}

    def latest_departure(origin_station: str, destination_station: str, arrive_by: str, step_free: bool = False) -> dict:
        """The latest time to leave one subway station and reach another by arrive_by (New York time, such as
        2026-12-08T00:30:00), from the MTA timetable. step_free avoids stairs and elevators that are out.
        12:30 am tonight is 00:30 on tomorrow's date. When the user names a line, put it in brackets after the
        station: "Kings Hwy (F)". Returns a candidate route or UNKNOWN."""
        try:
            return slim(watch.latest_departure(origin_station, destination_station, arrive_by=arrive_by,
                                               step_free=step_free))
        except ValueError as problem:
            return {"error": str(problem)}

    def watch_trip(origin_station: str, destination_station: str, arrive_by: str, step_free: bool = False) -> dict:
        """Save a subway trip and watch it for elevator outages. Use only when the user asks to save or watch
        it. Takes the same inputs as latest_departure."""
        try:
            return slim(watch.watch_trip({"origin": origin_station, "destination": destination_station,
                                          "arrive_by": arrive_by, "step_free": step_free}, owner=session_id))
        except ValueError as problem:
            return {"error": str(problem)}

    def route_affected() -> dict:
        """Check the user's saved subway trips for elevator outages. A proposed new plan changes nothing until
        the user accepts it in the app."""
        watch.expire_reports()
        watch.recheck()
        return {"now": watch.clock().isoformat(timespec="minutes"), "trips": watch.trips_of(session_id)}

    return [recorded(t) for t in (elevator_status, verify_elevator_out, latest_departure, watch_trip, route_affected)]
