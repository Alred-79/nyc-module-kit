"""plan_route: walking and transit options from open data only (Transitous and the MTA). Never Google.

Transitous (https://transitous.org) plans trips from public timetables and OpenStreetMap. For a step-free
trip, every subway platform where the person boards or leaves goes through backend/timetable.py's StepFree
rules: the MTA lists it as accessible, and no elevator there is out (MTA feed, verified rider reports, or
`ban`). Other transit (buses, rail) can't be checked with our data: Transitous marks even NYC buses
"NOT_ACCESSIBLE", so its flag is not used. Options that can't be checked are left out and listed with the
reason. Options are "candidate" routes, never "safe". When nothing can be checked the answer is UNKNOWN.

Each option's legs have the shape latest_departure uses (subway legs carry from_stop and to_stop), so a
chosen option can be passed to route_affected and watch_trip.
"""
import hashlib
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

from .http import Http, HttpError

TRANSITOUS_URL = "https://api.transitous.org/api/v5/plan"
SOURCE = "transitous"
ATTRIBUTION = ("Trips by Transitous (https://transitous.org/sources/), from MTA timetables and OpenStreetMap "
               "data (c) OpenStreetMap contributors")
SUBWAY_PREFIX = "us-ny-MTA-NYCSubway_"
PROFILES = ("standard", "stroller", "wheelchair", "ebike")
NEEDS_STEP_FREE = ("stroller", "wheelchair")
REQUESTED, REQUESTED_STEP_FREE, MAX_OPTIONS, MAX_LEFT_OUT = 5, 8, 3, 5
TIMEOUT_SECONDS = 15
CANDIDATE = {True: "candidate step-free route", False: "candidate route"}
NYC = ZoneInfo("America/New_York")


def _headers():
    """Transitous asks every client to name itself and give a contact. Set TRANSITOUS_CONTACT to a team
    website or address before real use; nothing personal is sent by default."""
    contact = os.environ.get("TRANSITOUS_CONTACT", "").strip()
    return {"User-Agent": "nyc-waypoint/0.3" + (f" (+{contact})" if contact else "")}


def _clock(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(NYC).isoformat(timespec="seconds")


def _seconds(text):
    return datetime.fromisoformat(text).timestamp()


def plan_request(start, end, when, *, arrive_by, step_free):
    params = {"fromPlace": f"{start['lat']},{start['lon']}", "toPlace": f"{end['lat']},{end['lon']}",
              "time": when.isoformat(timespec="seconds"), "arriveBy": "true" if arrive_by else "false",
              "numItineraries": REQUESTED_STEP_FREE if step_free else REQUESTED}
    if step_free:
        # Ask for more, because many will fail the check. Not transitModes=SUBWAY: on 2026-12-07 Transitous
        # returned no trips at all with it, even where subway-only trips exist.
        params["pedestrianProfile"] = "WHEELCHAIR"
    return params


def _place_name(place, start_name, end_name):
    name = " ".join(str(place.get("name") or "").split())
    return {"START": start_name, "END": end_name}.get(name, name)


def parse_itineraries(body, start_name="Start", end_name="Destination"):
    """Transitous itineraries (and walk-only `direct` ones) as options, without labels or checks.
    Options with a cancelled train or bus are dropped. Times are New York time."""
    out = []
    for it in [*(body.get("itineraries") or []), *(body.get("direct") or [])]:
        legs, cancelled = [], False
        for raw in it["legs"]:
            mode = str(raw["mode"]).lower()
            if mode != "walk" and raw.get("cancelled"):
                cancelled = True
            leg = {"mode": mode, "route": raw.get("routeShortName") or None,
                   "from": _place_name(raw["from"], start_name, end_name),
                   "to": _place_name(raw["to"], start_name, end_name),
                   "depart": _clock(raw["startTime"]), "arrive": _clock(raw["endTime"])}
            if mode == "walk":
                leg["distance_meters"] = round(raw["distance"]) if raw.get("distance") else None
            else:
                leg["headsign"] = raw.get("headsign")
                leg["live_times"] = bool(raw.get("realTime"))
                for end in ("from", "to"):
                    stop = str(raw[end].get("stopId") or "")
                    if mode == "subway" and stop.startswith(SUBWAY_PREFIX):
                        leg[f"{end}_stop"] = stop[len(SUBWAY_PREFIX):]   # MTA platform id, e.g. R20S
                    else:
                        leg[f"{end}_stop_id"] = stop or None
            legs.append(leg)
        if legs and not cancelled:
            out.append({"depart": _clock(it["startTime"]), "arrive": _clock(it["endTime"]),
                        "duration_seconds": int(it["duration"]), "transfers": int(it.get("transfers") or 0),
                        "legs": legs})
    return out


def check_step_free(option, rules, stations):
    """("ok" | "blocked" | "unknown", reasons, elevators). Uses timetable.StepFree; walking legs are not checked."""
    blocked, unknown, elevators = [], [], set()
    for leg in option["legs"]:
        if leg["mode"] == "walk":
            continue
        line = f"{leg['route']} {leg['mode']}" if leg["route"] else leg["mode"]
        if leg["mode"] != "subway" or not (leg.get("from_stop") and leg.get("to_stop")):
            unknown.append(f"the {line} from {leg['from']} can't be checked with MTA elevator data")
            continue
        for stop, when in ((leg["from_stop"], leg["depart"]), (leg["to_stop"], leg["arrive"])):
            name = f"{stations.name(stop)} ({leg['route']})"
            if stations.row(stop) is None:
                unknown.append(f"{name} is not in the MTA station list")
            elif not rules.accessible(stop):
                blocked.append(f"{name} is not listed as accessible")
            else:
                out = rules.blocking(stop, _seconds(when))
                if out:
                    elevators |= out
                    blocked.append(f"elevator {', '.join(sorted(out))} at {name} is out")
    if blocked:
        return "blocked", blocked, elevators
    return ("unknown", unknown, elevators) if unknown else ("ok", [], elevators)


def _point(stations, place, name, bad_place):
    """{"lat", "lon", "name"} from {lat, lng|lon}, (lat, lng), {"station_id"} or a station name."""
    if isinstance(place, dict) and place.get("station_id"):
        wanted = str(place["station_id"])
        rows = [r for r in stations.by_stop.values() if wanted in (r["gtfs_stop_id"], r["complex_id"])]
        if not rows:
            raise bad_place(f"{name}: unknown station_id")
        row = rows[0]
    elif isinstance(place, str):
        found = stations.find(place)
        if not found:
            raise bad_place(f"{name}: no subway station matches that name")
        if len(found) > 1:
            options = [f"{r['stop_name']} ({r['daytime_routes'].replace(' ', '/')})" for r in found.values()][:8]
            raise bad_place(f"{name}: more than one station matches. Say which: " + "; ".join(options))
        row = next(iter(found.values()))
    else:
        try:
            lat, lon = ((place["lat"], place.get("lng", place.get("lon"))) if isinstance(place, dict)
                        else tuple(place))
            lat, lon = float(lat), float(lon)
        except (KeyError, TypeError, ValueError):
            raise bad_place(f"{name} must be lat and lng, a station_id or a station name") from None
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise bad_place(f"{name}: lat and lng are out of range")
        return {"lat": lat, "lon": lon, "name": "Start" if name == "origin" else "Destination"}
    return {"lat": float(row["gtfs_latitude"]), "lon": float(row["gtfs_longitude"]),
            "name": f"{row['stop_name']} ({row['daytime_routes'].replace(' ', '/')})"}


def _timetable_option(reply, step_free):
    """latest_departure's answer as an option. The walk to and from the station is an estimate."""
    found = reply["answer"]
    return {"depart": found["leave_at"], "arrive": found["arrive_at"],
            "duration_seconds": round(_seconds(found["arrive_at"]) - _seconds(found["leave_at"])),
            "transfers": max(len(found["legs"]) - 1, 0), "legs": found["legs"],
            "label": CANDIDATE[step_free], "source": "mta-timetable",
            "freshness": reply["reason"] + " Walking time to and from the station is estimated."}


def plan_route(origin, dest, at=None, *, step_free=False, arrive_by=False, ban=None, profile="standard",
               watch=None, http=None):
    """Route options from origin to dest, leaving at `at` (or arriving by it when arrive_by).

    Returns a reply {answer, reason, as_of, evidence, status}. answer: {options, left_out, step_free, profile,
    attribution}; each option has label, depart, arrive, duration_seconds, transfers, legs, source, freshness.
    profile "wheelchair" or "stroller" means step_free. ban: elevator ids to treat as out (step-free only).
    Raises BadPlace (a ValueError) for a place we can't read."""
    from backend import mta, timetable
    from backend import watch as watch_module
    from backend.mta import facts

    watch = watch or watch_module.shared()
    profile = str(profile or "standard").lower()
    if profile not in PROFILES:
        raise ValueError(f"profile must be one of {', '.join(PROFILES)}")
    if profile == "ebike":
        return watch._reply(None, "E-bike routes aren't built yet, so there is no answer.", [], "unknown")
    step_free = bool(step_free) or profile in NEEDS_STEP_FREE
    when = watch_module.parse_time(at, "at") if at else watch.clock()
    stations = watch._stations()
    start = _point(stations, origin, "origin", watch_module.BadPlace)
    end = _point(stations, dest, "destination", watch_module.BadPlace)

    rules, blocks, feed_as_of = None, [], None
    if step_free:
        blocks, feed_as_of = watch._blocks(ban)
        if feed_as_of is None:
            return watch._reply(None, watch_module.NO_FEED, [], "stale")
        rules = timetable.StepFree(stations, watch.data.elevators(), blocks)

    options, left_out, evidence, problem, fetched = [], [], [], None, None
    if mta.offline():
        problem = "offline mode, so Transitous was not asked"
    else:
        try:
            body = (http or Http(timeout=TIMEOUT_SECONDS, retry=False)).get_json(
                TRANSITOUS_URL, plan_request(start, end, when, arrive_by=arrive_by, step_free=step_free), _headers())
            fetched = mta.iso(datetime.now(NYC))
            record = {"source": SOURCE, "first_seen": fetched, "fetched_at": fetched,
                      "raw_hash": "sha256:" + hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()}
            for option in parse_itineraries(body, start["name"], end["name"]):
                if step_free:
                    status, why, _ = check_step_free(option, rules, stations)
                    if status != "ok":
                        left_out.append({"depart": option["depart"], "arrive": option["arrive"],
                                         "status": status, "why": why})
                        continue
                live = any(leg.get("live_times") for leg in option["legs"])
                option.update(label=CANDIDATE[step_free], source=SOURCE, freshness=(
                    f"{'Live and scheduled' if live else 'Scheduled'} times from Transitous, fetched {fetched[11:16]}"
                    + (f"; elevator outages as of {feed_as_of[11:16]}" if step_free else "")))
                options.append(option)
                if step_free:
                    stops = {stop for leg in option["legs"] for stop in (leg.get("from_stop"), leg.get("to_stop")) if stop}
                    evidence += [watch.data.fact("station_accessible", {"station": stop},
                                                 {k: stations.row(stop).get(k) for k in
                                                  ("gtfs_stop_id", "stop_name", "ada", "ada_northbound", "ada_southbound")},
                                                 "stations") for stop in sorted(stops)]
                evidence += [facts.fact("scheduled_trip", {"stop": leg.get("from_stop") or leg["from"]}, leg, record)
                             for leg in option["legs"] if leg["mode"] != "walk"] or \
                    [facts.fact("walking_route", {"from": start["name"]}, option["legs"][0], record)]
        except HttpError as err:
            problem = f"Transitous could not be reached ({err.status or 'no answer'})"
        except (KeyError, TypeError, ValueError, AttributeError):
            problem = "Transitous sent an answer we could not read"

    if not options and arrive_by:
        # The MTA timetable search only uses platforms StepFree allows, so it can find a trip Transitous missed.
        place = {o: (p if isinstance(p, str) or (isinstance(p, dict) and p.get("station_id"))
                     else {"lat": q["lat"], "lon": q["lon"]})
                 for o, p, q in (("origin", origin, start), ("dest", dest, end))}
        try:
            found = watch.latest_departure(place["origin"], place["dest"], arrive_by=when,
                                           step_free=step_free, ban=ban)
        except ValueError:  # BadPlace: no station near enough, or the same station
            found = None
        if found and found["answer"] != facts.UNKNOWN:
            options.append(_timetable_option(found, step_free))
            evidence += found["evidence"]

    if arrive_by:
        options.sort(key=lambda o: _seconds(o["depart"]), reverse=True)
    else:
        options.sort(key=lambda o: _seconds(o["arrive"]))
    options = options[:MAX_OPTIONS]
    label = CANDIDATE[step_free]
    if not options:
        if left_out:
            why = "; ".join(dict.fromkeys(w for x in left_out for w in x["why"]))
            reason = f"No {label} could be confirmed: {why}. That does not mean there is no way."
        else:
            reason = f"No {label} found" + (f": {problem}." if problem else ".")
        return watch._reply(None, reason, [], "unknown")

    if step_free:
        evidence.append(watch.data.fact("elevator_outages_checked", {}, {"rows": len(blocks)}, "outages"))
    reason = f"{len(options)} {label}{'s' if len(options) > 1 else ''}"
    reason += f", from Transitous fetched {fetched[11:16]}" if fetched else f" from the MTA timetable ({problem})"
    if step_free:
        reason += (f"; elevator outages as of {feed_as_of[11:16]}. Candidate only: walking parts are not checked, "
                   "so check the signs at each station")
    if left_out:
        reason += f". {len(left_out)} other option{'s' if len(left_out) > 1 else ''} left out (see left_out)"
    answer = {"options": options, "left_out": left_out[:MAX_LEFT_OUT], "step_free": step_free, "profile": profile,
              "attribution": ATTRIBUTION}
    as_of = min(filter(None, (fetched, feed_as_of)), default=None)
    return watch._reply(answer, reason + ".", evidence, as_of=as_of)
