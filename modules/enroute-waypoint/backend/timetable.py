"""Latest departure on the subway, from the MTA supplemented timetable (planned work for about 7 days).

`latest()` scans the timetable backwards from the arrival limit, so it finds the true latest departure in
the timetable, not a guess. A step-free search may only board, change or leave where `StepFree.allows`.
"""
import csv
import io
import json
import math
import os
import tempfile
import threading
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

from . import mta

ZIP_URL = "https://rrgtfsfeeds.s3.amazonaws.com/gtfs_supplemented.zip"
ZIP_SECONDS = 6 * 3600
SOURCE = "gtfs_supplemented"
DEFAULT_CHANGE_SECONDS = 180
WINDOW = timedelta(hours=6)             # how far before the arrival limit to look
WALK_METERS = 800
WALK_SPEED, WALK_INDIRECT = 1.0, 1.3    # metres a second, and streets are not straight lines
# Timetable route ids as riders know them.
LINE_NAMES = {"GS": "S", "FS": "S", "H": "S", "SI": "SIR", "6X": "6", "7X": "7", "FX": "F"}


class TimetableUnavailable(RuntimeError):
    pass


def _seconds(text):
    h, m, s = text.split(":")
    return int(h) * 3600 + int(m) * 60 + int(s)


def _rows(archive, name):
    return csv.DictReader(io.TextIOWrapper(archive.open(name), "utf-8-sig"))


def service_day(archive, day):
    """Timetable rows for one service day: {"stops", "changes", "trips": [[route, [[stop, arr, dep], ...]], ...]}.
    Times are seconds after the start of the service day and may pass 24:00."""
    key, weekday = day.strftime("%Y%m%d"), day.strftime("%A").lower()
    info = next(_rows(archive, "feed_info.txt"))
    if not info["feed_start_date"] <= key <= info["feed_end_date"]:
        raise TimetableUnavailable("the MTA timetable does not cover that day")
    running = {r["service_id"] for r in _rows(archive, "calendar.txt")
               if r[weekday] == "1" and r["start_date"] <= key <= r["end_date"]}
    for r in _rows(archive, "calendar_dates.txt"):
        if r["date"] == key:
            (running.add if r["exception_type"] == "1" else running.discard)(r["service_id"])
    routes = {r["trip_id"]: r["route_id"] for r in _rows(archive, "trips.txt") if r["service_id"] in running}
    calls = {}
    for r in _rows(archive, "stop_times.txt"):
        if r["trip_id"] in routes:
            calls.setdefault(r["trip_id"], []).append(
                (int(r["stop_sequence"]), r["stop_id"], _seconds(r["arrival_time"]), _seconds(r["departure_time"])))
    return {"trips": [[routes[t], [list(c[1:]) for c in sorted(rows)]] for t, rows in calls.items()],
            "changes": [[r["from_stop_id"], r["to_stop_id"], int(r["min_transfer_time"] or DEFAULT_CHANGE_SECONDS)]
                        for r in _rows(archive, "transfers.txt")]}


class Timetables:
    """Service days, loaded when first asked for. Saved mode has one evening in fixtures/mta/timetable.json."""

    def __init__(self, data, zip_path=None, fetch=None):
        self._data = data
        self._zip = Path(zip_path or os.environ.get("MTA_TIMETABLE_ZIP")
                         or Path(tempfile.gettempdir()) / "waypoint-gtfs-supplemented.zip")
        self._fetch = fetch or (lambda: mta.snapshots.fetch(ZIP_URL, timeout=120))
        self._days, self._stamp, self._lock = {}, None, threading.Lock()

    def day(self, day):
        """(service day rows, as_of). Raises TimetableUnavailable."""
        if self._data.saved:
            saved = mta.load_saved("timetable")
            if saved["date"] != day.isoformat():
                raise TimetableUnavailable(f"the saved timetable only covers the evening of {saved['date']}")
            return saved, saved["as_of"]
        with self._lock:
            self._refresh()
            if day not in self._days:
                with zipfile.ZipFile(self._zip) as archive:
                    self._days = {d: v for d, v in self._days.items() if abs((d - day).days) <= 1}
                    self._days[day] = service_day(archive, day)
            return self._days[day], mta.iso(datetime.fromtimestamp(self._stamp, mta.NYC))

    def _refresh(self):
        stamp = self._zip.stat().st_mtime if self._zip.exists() else None
        if stamp is None or time.time() - stamp > ZIP_SECONDS:
            try:
                body = self._fetch()
                zipfile.ZipFile(io.BytesIO(body)).close()
                part = self._zip.with_suffix(f".{os.getpid()}.part")
                part.write_bytes(body)
                part.replace(self._zip)
                stamp = self._zip.stat().st_mtime
            except (OSError, RuntimeError, zipfile.BadZipFile) as problem:
                if stamp is None:
                    raise TimetableUnavailable("the MTA timetable could not be downloaded") from problem
        if stamp != self._stamp:
            self._days, self._stamp = {}, stamp


class Stations:
    def __init__(self, rows):
        self.by_stop = {r["gtfs_stop_id"]: r for r in rows}

    def row(self, platform):
        return self.by_stop.get(platform) or self.by_stop.get(platform[:-1])

    def name(self, platform):
        row = self.row(platform)
        return row["stop_name"] if row else platform

    def complex(self, platform):
        row = self.row(platform)
        return row["complex_id"] if row else platform

    def find(self, text):
        """Complexes matching a name ("Jay St"), with optional lines in brackets: "Church Av (B/Q)"."""
        name, _, lines = str(text).partition("(")
        wanted, lines = mta.words(name), {w.upper() for w in mta.words(lines)}
        rows = [r for r in self.by_stop.values() if not lines or lines & set(r["daytime_routes"].split())]
        found = [r for r in rows if wanted and mta.words(r["stop_name"]) == wanted] or \
                [r for r in rows if wanted and set(wanted) <= set(mta.words(r["stop_name"]))]
        out = {}
        for r in found:
            out.setdefault(r["complex_id"], r)
        return out

    def near(self, lat, lng):
        """{complex_id: walking seconds}, an estimate, for stations within 800 m."""
        out = {}
        for r in self.by_stop.values():
            dy = (float(r["gtfs_latitude"]) - lat) * 111_320
            dx = (float(r["gtfs_longitude"]) - lng) * 111_320 * math.cos(math.radians(lat))
            meters = math.hypot(dx, dy)
            if meters <= WALK_METERS:
                walk = round(meters * WALK_INDIRECT / WALK_SPEED)
                out[r["complex_id"]] = min(walk, out.get(r["complex_id"], walk))
        return out


class StepFree:
    """Where a person who can't use stairs may board, change or leave.

    A platform counts only if the MTA lists it as accessible and no elevator serving that part of the
    station complex is out. An elevator row names daytime lines, but other trains use the same platforms
    at night (the N at Jay St), so an outage blocks every train there, both ways. An outage that matches
    no line blocks the whole complex."""

    def __init__(self, stations, elevators, outages):
        """outages: [(equipment_id, first second, last second)], from MtaData.outage_times and verified reports."""
        self.stations, self.blocked = stations, {}
        for equipment_id, start, end in outages:
            row = elevators.get(equipment_id)
            if row is None:
                continue  # an escalator, or not in the list
            here = [s for s in stations.by_stop.values() if s["complex_id"] == row.get("stationcomplexid")]
            lines = {x.strip().upper() for x in (row.get("linesservedbyelevator") or "").split("/")}
            for stop in [s for s in here if lines & set(s["daytime_routes"].upper().split())] or here:
                self.blocked.setdefault(stop["gtfs_stop_id"], []).append((equipment_id, start, end))

    def blocking(self, platform, when):
        """Elevators that stop a person who can't use stairs from using this platform at that second."""
        row = self.stations.row(platform)
        return {e for e, start, end in self.blocked.get(row["gtfs_stop_id"], ()) if start <= when <= end} if row else set()

    def accessible(self, platform):
        row = self.stations.row(platform)
        if row is None:
            return False
        if row["ada"] == "1":
            return True
        side = {"N": "ada_northbound", "S": "ada_southbound"}.get(platform[-1])
        return row["ada"] == "2" and side is not None and row.get(side) == "1"

    def allows(self, platform, when):
        return self.accessible(platform) and not self.blocking(platform, when)


def _add_way_on(ways, be_by, leg):
    """Keep only ways on that leave later or get home sooner than the others."""
    i = len(ways)
    while i and ways[i - 1][0] < be_by:
        i -= 1
    if i and ways[i - 1][1]["home"] <= leg["home"]:
        return
    ways[i:] = [(be_by, leg)] + [w for w in ways[i:] if w[1]["home"] < leg["home"]]


def latest(days, stations, origins, destinations, arrive_by, allows=lambda platform, when: True):
    """The latest journey that arrives in time, or None.

    days: [(service day start, rows)]. origins/destinations: {complex_id: walking seconds}.
    Returns {"leave_at", "arrive_at", "legs"}; leave_at includes the walk to the station."""
    limit, earliest = arrive_by.timestamp(), (arrive_by - WINDOW).timestamp()
    hops = []
    changes = {}
    for start, rows in days:
        base = start.timestamp()
        for a, b, seconds in rows["changes"]:
            changes.setdefault(b, {})[a] = seconds
        for n, (route, calls) in enumerate(rows["trips"]):
            if base + calls[-1][1] < earliest or base + calls[0][2] > limit:
                continue
            trip = (base, n)
            for i in range(len(calls) - 1):
                dep, arr = base + calls[i][2], base + calls[i + 1][1]
                if dep >= earliest and arr <= limit:
                    hops.append((dep, i, trip, route, calls[i][0], calls[i + 1][0], arr))
    hops.sort(key=lambda h: (h[0], h[1]), reverse=True)

    onward = {}     # station -> ways on, latest first; each later one in the list gets home sooner
    trip_exit = {}  # trip -> (arrive home, legs after this one, platform to leave at, arrival there, next leg)
    best = None     # (leave_at, leg)
    for dep, _, trip, route, here, there, arr in hops:
        if allows(there, arr):
            options = [trip_exit[trip]] if trip in trip_exit else []
            walk = destinations.get(stations.complex(there))
            if walk is not None and arr + walk <= limit:
                options.append((arr + walk, 0, there, arr, None))
            for be_by, leg in reversed(onward.get(there[:-1], ())):
                if be_by >= arr:
                    options.append((leg["home"], leg["count"], there, arr, leg))
                    break
            if options:
                trip_exit[trip] = min(options, key=lambda o: o[:2])
        if trip not in trip_exit or not allows(here, dep):
            continue
        home, count, off, off_at, after = trip_exit[trip]
        leg = {"route": route, "from": here, "to": off, "depart": dep, "arrive": off_at, "next": after,
               "home": home, "count": count + 1}
        walk = origins.get(stations.complex(here))
        if walk is not None and (best is None or (dep - walk, -home) > (best[0], -best[1]["home"])):
            best = (dep - walk, leg)
        for other, seconds in {here[:-1]: DEFAULT_CHANGE_SECONDS, **changes.get(here[:-1], {})}.items():
            _add_way_on(onward.setdefault(other, []), dep - seconds, leg)
        if best and dep < best[0]:
            break  # every remaining train leaves earlier than the best departure
    if best is None:
        return None
    legs, leg = [], best[1]
    while leg:
        legs.append(leg)
        leg = leg["next"]

    def clock(seconds):
        return mta.iso(datetime.fromtimestamp(seconds, mta.NYC))
    end_walk = destinations[stations.complex(legs[-1]["to"])]
    return {"leave_at": clock(best[0]), "arrive_at": clock(legs[-1]["arrive"] + end_walk),
            "legs": [{"mode": "subway", "route": LINE_NAMES.get(x["route"], x["route"]),
                      "from": stations.name(x["from"]), "from_stop": x["from"],
                      "to": stations.name(x["to"]), "to_stop": x["to"],
                      "depart": clock(x["depart"]), "arrive": clock(x["arrive"])} for x in legs]}


def save_evening(zip_path, day, routes, start_hour, out_path, as_of):
    """Cut one evening of some lines out of the full timetable, for tests and offline mode."""
    with zipfile.ZipFile(zip_path) as archive:
        rows = service_day(archive, day)
    trips = []
    for route, calls in rows["trips"]:
        late = [c for c in calls if c[2] >= start_hour * 3600]
        if route in routes and len(late) > 1:
            trips.append([route, late])
    used = {c[0][:-1] for _, calls in trips for c in calls}
    changes = [c for c in rows["changes"] if c[0] in used and c[1] in used]
    Path(out_path).write_text(json.dumps({"as_of": as_of, "date": day.isoformat(), "routes": sorted(routes),
                                          "from_hour": start_hour, "changes": changes, "trips": trips},
                                         separators=(",", ":")) + "\n")
