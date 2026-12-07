"""Rebuild the saved MTA copies in fixtures/mta/ (needs the internet):  python3 -m backend.mta_fixtures

Outage rows are kept exactly as the MTA sent them. The other files keep only the columns we use.
"""
import json
from datetime import datetime

from . import mta, timetable

KEEP = {
    "equipment": ("station", "equipmentno", "equipmenttype", "serving", "ADA", "isactive", "linesservedbyelevator",
                  "stationcomplexid", "alternativeroute"),
    "stations": ("gtfs_stop_id", "complex_id", "stop_name", "borough", "daytime_routes", "gtfs_latitude",
                 "gtfs_longitude", "ada", "ada_northbound", "ada_southbound"),
    "history": ("month", "equipment_code", "unscheduled_outages"),
}
EVENING_ROUTES = {"A", "B", "C", "D", "F", "G", "L", "N", "Q", "R"}
EVENING_FROM_HOUR = 21


def main():
    live = mta.MtaData(use_saved=False)
    mta.FIXTURES.mkdir(parents=True, exist_ok=True)
    for name in mta.SOURCES:
        data = live.get(name)
        if data is None:
            raise SystemExit(f"{name}: the live feed did not answer")
        rows = data["rows"]
        if name == "history":
            months = sorted({r["month"] for r in rows})[-6:]
            rows = [r for r in rows if r["month"] in months]
        if name in KEEP:
            rows = [{k: r[k] for k in KEEP[name] if k in r} for r in rows]
        text = ",\n".join(json.dumps(r, separators=(",", ":")) for r in rows)
        (mta.FIXTURES / f"{name}.json").write_text(
            f'{{"as_of":"{data["as_of"]}","url":{json.dumps(mta.SOURCES[name][0])},"rows":[\n{text}\n]}}\n')
    tables = timetable.Timetables(live)
    today = datetime.fromisoformat(live.get("outages")["as_of"]).date()
    _, as_of = tables.day(today)
    timetable.save_evening(tables._zip, today, EVENING_ROUTES, EVENING_FROM_HOUR,
                           mta.FIXTURES / "timetable.json", as_of)


if __name__ == "__main__":
    main()
