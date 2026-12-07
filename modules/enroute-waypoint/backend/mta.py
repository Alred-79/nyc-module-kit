"""MTA open data for elevator checks and step-free trips. None of these feeds needs a key.

Live by default; NAV_MODE=offline uses the saved copies in fixtures/mta/ (python3 -m backend.mta_fixtures
rebuilds them). A failed live outage feed is reported as missing, never replaced by the saved copy: old
outages must not look current. Lists that change slowly (equipment, stations, monthly history) do fall
back to the saved copy, with its own date.
"""
import hashlib
import json
import os
import re
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from foundation import facts, snapshots  # noqa: E402

NYC = ZoneInfo("America/New_York")
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "mta"
ENE = "https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/nyct%2F"
SOCRATA = "https://data.ny.gov/resource/"
SOURCES = {  # name: (url, seconds to keep a copy)
    "outages": (ENE + "nyct_ene.json", 60),
    "equipment": (ENE + "nyct_ene_equipments.json", 86400),
    "stations": (SOCRATA + "39hk-dx4f.json?$limit=1000", 86400),
    "history": (SOCRATA + "rc78-7x78.json?$select=month,equipment_code,unscheduled_outages"
                "&$where=equipment_type='Elevator'&$order=month%20DESC&$limit=4000", 86400),
}
SOURCE_IDS = {"outages": "nyct_ene", "equipment": "nyct_ene_equipments", "stations": "39hk-dx4f",
              "history": "rc78-7x78"}
RETRY_AFTER = 30  # seconds before a failed feed is tried again


def now_nyc():
    return datetime.now(NYC)


def iso(moment):
    return moment.astimezone(NYC).isoformat(timespec="seconds")


def mta_time(text):
    """'12/07/2026 01:50:00 PM' (New York time) as an aware ISO string, or None."""
    try:
        return datetime.strptime(text, "%m/%d/%Y %I:%M:%S %p").replace(tzinfo=NYC).isoformat()
    except (TypeError, ValueError):
        return None


def offline():
    return os.environ.get("NAV_MODE", "").strip().lower() == "offline"


def words(text):
    """Lower-case words for matching station names: 'Jay St-Metro Tech' and 'Jay St MetroTech' agree."""
    text = re.sub(r"\bmetro tech\b", "metrotech", re.sub(r"[^a-z0-9]+", " ", str(text).lower()))
    swaps = {"street": "st", "avenue": "av", "ave": "av", "square": "sq", "center": "ctr", "road": "rd",
             "parkway": "pkwy", "highway": "hwy", "boulevard": "blvd"}
    return [swaps.get(re.sub(r"(?<=\d)(st|nd|rd|th)$", "", w), re.sub(r"(?<=\d)(st|nd|rd|th)$", "", w))
            for w in text.split()]


class MtaData:
    """Rows from each source as {"as_of", "rows", "raw_hash"}; None when there is no usable copy."""

    def __init__(self, use_saved=None, fetch=snapshots.fetch, clock=time.monotonic):
        self._use_saved, self._fetch, self._clock = use_saved, fetch, clock
        self._cache, self._lock = {}, threading.Lock()

    @property
    def saved(self):
        return offline() if self._use_saved is None else self._use_saved

    def get(self, name):
        if self.saved:
            return load_saved(name)
        with self._lock:
            kept = self._cache.get(name)
            if kept and self._clock() < kept[0]:
                return kept[1]
            url, seconds = SOURCES[name]
            try:
                body = self._fetch(url.replace("'", "%27"))
                rows = json.loads(body)
                if not isinstance(rows, list) or not rows:  # some elevator is always out; [] means a broken feed
                    raise ValueError("no rows")
                data = {"as_of": iso(now_nyc()), "rows": rows,
                        "raw_hash": "sha256:" + hashlib.sha256(body).hexdigest()}
            except (OSError, ValueError, RuntimeError):
                data, seconds = (None if name == "outages" else load_saved(name)), RETRY_AFTER
            self._cache[name] = (self._clock() + seconds, data)
            return data

    # -- lookups ------------------------------------------------------------------------------
    def elevators(self):
        """{equipment_id: equipment row} for elevators only."""
        return {r["equipmentno"]: r for r in self.get("equipment")["rows"] if r.get("equipmenttype") == "EL"}

    def equipment(self, equipment_id):
        row = next((r for r in self.get("equipment")["rows"] if r.get("equipmentno") == equipment_id), None)
        return {"equipment_id": equipment_id, "station": row["station"], "type": row.get("equipmenttype"),
                "serving": row.get("serving")} if row else None

    def find_elevators(self, station):
        """Elevators at the best-matching station name. More than one station can share a name."""
        wanted = words(station)
        if not wanted:
            return []
        rows = list(self.elevators().values())
        exact = [r for r in rows if words(r["station"]) == wanted]
        return exact or [r for r in rows if set(wanted) <= set(words(r["station"]))]

    def outages_for(self, equipment_id, feed):
        """Feed rows for one elevator, unaltered, with their times parsed beside them."""
        return [{"row": r, "starts_at": mta_time(r.get("outagedate")),
                 "returns_at": mta_time(r.get("estimatedreturntoservice")),
                 "planned": r.get("isupcomingoutage") == "Y"}
                for r in feed["rows"] if r.get("equipment") == equipment_id]

    def outage_times(self, now):
        """([(equipment_id, first second, last second)], feed as_of), or (None, None) without a feed."""
        feed = self.get("outages")
        if feed is None:
            return None, None
        out = []
        for row in feed["rows"]:
            start, back = (mta_time(row.get(k)) for k in ("outagedate", "estimatedreturntoservice"))
            start = datetime.fromisoformat(start).timestamp() if start else 0
            back = datetime.fromisoformat(back).timestamp() if back else float("inf")
            if row.get("isupcomingoutage") != "Y":  # out now
                start = 0
                if back <= now.timestamp():
                    back = float("inf")  # past its estimated return and still listed
            out.append((row.get("equipment"), start, back))
        return out, feed["as_of"]

    def check_inputs(self, equipment_id, now, reports=(), score=None):
        """Everything verify_elevator_out needs, as plain JSON data."""
        feed, history = self.get("outages"), self.get("history")
        return {
            "now": iso(now), "equipment": self.equipment(equipment_id), "reports": list(reports),
            "snapshots": [{"as_of": feed["as_of"], "outages": self.outages_for(equipment_id, feed)}] if feed else [],
            "history": [{"month": r["month"][:7], "unscheduled_outages": int(float(r["unscheduled_outages"]))}
                        for r in history["rows"] if r.get("equipment_code") == equipment_id
                        and r.get("month") and r.get("unscheduled_outages") not in (None, "")],
            "history_as_of": history["as_of"], "score": score if score is not None else published_score(),
        }

    def fact(self, kind, place, value, name):
        """A cited row, in the shared Fact shape."""
        data = self.get(name)
        record = {"source": SOURCE_IDS[name], "first_seen": data["as_of"], "fetched_at": data["as_of"],
                  "raw_hash": data["raw_hash"]}
        return facts.fact(kind, place, value, record)


_saved = {}


def load_saved(name):
    if name not in _saved:
        body = (FIXTURES / f"{name}.json").read_bytes()
        _saved[name] = {**json.loads(body), "raw_hash": "sha256:" + hashlib.sha256(body).hexdigest()}
    return _saved[name]


def published_score():
    """The check's score on our labelled cases (python3 -m backend.elevator_score writes it)."""
    try:
        return json.loads((FIXTURES.parent / "elevator_score.json").read_text())["published"]
    except (OSError, ValueError, KeyError):
        return {}


