"""Bounded public data adapters. Only the server creates queries and source URLs."""

from __future__ import annotations

import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from functools import partial
from http.client import HTTPException
from statistics import mean
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
MTA = "https://data.ny.gov/resource/5wq4-mkjj.json"
STATIONS = "https://data.ny.gov/resource/5f5g-n3cz.json"
STATIONS_PAGE = "https://data.ny.gov/d/5f5g-n3cz"
DOT = "https://data.cityofnewyork.us/resource/cqsj-cfgu.json"
DOHMH = "https://data.cityofnewyork.us/resource/43nn-pn8j.json"
NWS = "https://api.weather.gov"
MARKET_RADIUS_M = 250
_SOCRATA_HOSTS = {"data.cityofnewyork.us", "data.ny.gov"}
_ALLOWED = _SOCRATA_HOSTS | {
    "api.weather.gov",
    "geosearch.planninglabs.nyc",
    "api-endpoint.mta.info",
}
_cache = {}
_lock = threading.Lock()
_slots = threading.BoundedSemaphore(4)
_next_call = {}
_executor = ThreadPoolExecutor(max_workers=4)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Provider redirect refused")


_http = urllib.request.build_opener(_NoRedirect())


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_json(url, params=None, *, cache_seconds=None):
    parsed = urllib.parse.urlsplit(url)
    if (
        parsed.scheme != "https"
        or parsed.netloc not in _ALLOWED
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Unrecognized provider URL")
    if params:
        url += "?" + urllib.parse.urlencode(params)
    key = (url, cache_seconds)
    with _lock:
        cached = _cache.get(key)
        if cached and cached[0] > time.monotonic():
            return cached[1]
    headers = {
        "User-Agent": os.getenv("NWS_USER_AGENT", "Foodies/1.0 (NYC pilot)"),
        "Accept": "application/json,application/geo+json",
    }
    if parsed.netloc in _SOCRATA_HOSTS and os.getenv("SOCRATA_APP_TOKEN"):
        headers["X-App-Token"] = os.environ["SOCRATA_APP_TOKEN"]
    with _lock:
        current = time.monotonic()
        reserved = max(current, _next_call.get(parsed.netloc, current))
        _next_call[parsed.netloc] = reserved + 0.25
    time.sleep(max(0, reserved - time.monotonic()))
    with (
        _slots,
        _http.open(urllib.request.Request(url, headers=headers), timeout=7) as response,
    ):
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("Provider response exceeded budget")
        value = (json.loads(raw), now_iso())
    with _lock:
        if len(_cache) >= 256:
            _cache.pop(next(iter(_cache)))
        ttl = (
            int(os.getenv("SOURCE_CACHE_SECONDS", "900"))
            if cache_seconds is None
            else cache_seconds
        )
        _cache[key] = (time.monotonic() + ttl, value)
    return value


def number(value):
    if isinstance(value, bool):
        raise ValueError("Invalid count")
    n = float(str(value).replace(",", ""))
    if not math.isfinite(n) or n < 0:
        raise ValueError("Invalid count")
    return n


def distance(lat1, lon1, lat2, lon2):
    a, b = math.radians(lat1), math.radians(lat2)
    h = (
        math.sin((b - a) / 2) ** 2
        + math.cos(a) * math.cos(b) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    )
    return 12742000 * math.asin(math.sqrt(h))


def nearby_stations(center, radius_m):
    """Find the nearest three official complex centroids within a true circular radius."""
    lat, lon = center
    angle = radius_m / 6371000
    dy = math.degrees(angle) + 0.000001
    dx = (
        math.degrees(math.asin(math.sin(angle) / math.cos(math.radians(lat))))
        + 0.000001
    )
    rows, retrieved = get_json(
        STATIONS,
        {
            "$select": "complex_id,display_name,borough,latitude,longitude,daytime_routes",
            "$where": (
                f"latitude between {lat - dy:.6f} and {lat + dy:.6f} "
                f"AND longitude between {lon - dx:.6f} and {lon + dx:.6f}"
            ),
            "$order": "complex_id",
            "$limit": 129,
        },
    )
    if not isinstance(rows, list) or len(rows) >= 129:
        raise ValueError("Incomplete station discovery response")
    boroughs = {
        "M": "Manhattan",
        "B": "Brooklyn",
        "BX": "Bronx",
        "Q": "Queens",
        "SI": "Staten Island",
    }
    sites = {}
    for row in rows:
        ident = str(row["complex_id"])
        name = row["display_name"]
        if (
            not re.fullmatch(r"[1-9][0-9]{0,5}", ident)
            or not isinstance(name, str)
            or not 0 < len(name.strip()) <= 175
        ):
            raise ValueError("Unsupported station record")
        latitude, longitude = float(row["latitude"]), float(row["longitude"])
        if not (40.49 <= latitude <= 40.92 and -74.26 <= longitude <= -73.70):
            raise ValueError("Unsupported station coordinates")
        meters = distance(lat, lon, latitude, longitude)
        if meters > radius_m:
            continue
        borough = boroughs[row["borough"].upper()]
        routes = [
            route
            for route in row.get("daytime_routes", "").upper().split()
            if re.fullmatch(r"[A-Z0-9]{1,4}", route)
        ]
        site = dict(
            id="mta-complex-" + ident,
            name=name.strip(),
            station=name.strip(),
            station_id=ident,
            routes=routes,
            transit_mode="staten_island_railway"
            if borough == "Staten Island"
            else "subway",
            complex_id=ident,
            borough=borough,
            latitude=latitude,
            longitude=longitude,
            street="Station area to scout. Select and check a nearby street curb.",
            discovery_source="official_station",
            distance_m=round(meters),
        )
        if ident in sites and site != sites[ident][1]:
            raise ValueError("Conflicting station coordinates or identity")
        sites[ident] = meters, site
    nearest = sorted(sites.values(), key=lambda item: (item[0], item[1]["id"]))
    return [site for _, site in nearest[:3]], retrieved


def comparable_hourly_dates(source, window):
    """Return the usable dates if all historical intervals cover the requested local hours."""
    if (
        not source
        or not window
        or source.get("freshness") not in ("within_window", "replay")
    ):
        return None
    start, end = window
    if start.minute or end.minute or start.utcoffset() != end.utcoffset():
        return None
    dates = set()
    try:
        for interval in source["observed_at"].split(", "):
            a, b = (datetime.fromisoformat(part) for part in interval.split("/"))
            a = (
                a.astimezone(start.tzinfo)
                if a.tzinfo
                else a.replace(tzinfo=start.tzinfo)
            )
            b = (
                b.astimezone(start.tzinfo)
                if b.tzinfo
                else b.replace(tzinfo=start.tzinfo)
            )
            if (
                a.weekday() != start.weekday()
                or a.time() != start.time()
                or b.time() != end.time()
                or b.date() - a.date() != end.date() - start.date()
                or a.utcoffset() != b.utcoffset()
                or any(
                    t.replace(fold=0).utcoffset() != t.replace(fold=1).utcoffset()
                    for t in (a, b)
                )
                or not 0 < (start.date() - a.date()).days <= 90
                or a.date() in dates
            ):
                return None
            dates.add(a.date())
    except (AttributeError, KeyError, ValueError, TypeError):
        return None
    return dates or None


def transit_summary(rows, station, windows, transit_mode="subway"):
    """Average of complete comparable shifts; fares/payment rows form disjoint strata."""
    seen, by_hour = {}, defaultdict(float)
    for row in rows:
        if (
            row["station_complex_id"] != station
            or row["transit_mode"].lower() != transit_mode
        ):
            continue
        stamp = datetime.fromisoformat(row["transit_timestamp"]).replace(tzinfo=None)
        key = (stamp, row["payment_method"], row["fare_class_category"])
        count = number(row["ridership"])
        if key in seen and seen[key] != count:
            raise ValueError("Conflicting fare-category rows")
        if key not in seen:
            by_hour[stamp] += count
            seen[key] = count
    totals, used = [], []
    for hours in windows:
        if hours and all(h in by_hour for h in hours):
            totals.append(sum(by_hour[h] for h in hours))
            used.append(
                f"{hours[0].isoformat()}/{(hours[-1] + timedelta(hours=1)).isoformat()}"
            )
    return (round(mean(totals)) if totals else None), used


def transit(candidate, shift, start, end):
    result = {"station_entries": None, "station": candidate["station"]}
    if not candidate["station_id"]:
        return result, None, "No subway station proxy for this pilot area."
    # Use only complete hourly bins that fit inside the requested shift.
    first = start.replace(minute=0, second=0, microsecond=0)
    if first < start:
        first += timedelta(hours=1)
    anchor = min(start.date(), datetime.now(NY).date())
    windows = []
    for offset in range(1, 57):
        day = anchor - timedelta(days=offset)
        if day.weekday() != start.weekday() or (start.date() - day).days > 90:
            continue
        delta = start.date() - day
        point = first.replace(tzinfo=None) - delta
        stop = end.replace(tzinfo=None) - delta
        hours = []
        while point + timedelta(hours=1) <= stop:
            # Floating Socrata timestamps cannot identify a repeated fall-back hour.
            if (
                point.replace(tzinfo=NY, fold=0).utcoffset()
                != point.replace(tzinfo=NY, fold=1).utcoffset()
            ):
                hours = []
                break
            hours.append(point)
            point += timedelta(hours=1)
        if hours:
            windows.append(hours)
        if len(windows) == 6:
            break
    if not windows:
        return result, None, "No comparable complete historical hours."
    ranges = " OR ".join(
        f"(transit_timestamp >= '{hours[0].isoformat()}' AND transit_timestamp < '{(hours[-1] + timedelta(hours=1)).isoformat()}')"
        for hours in windows
    )
    rows, retrieved = get_json(
        MTA,
        {
            "$select": "station_complex_id,transit_mode,transit_timestamp,payment_method,fare_class_category,ridership",
            "$where": f"station_complex_id='{candidate['station_id']}' AND ({ranges})",
            "$limit": 5001,
        },
    )
    if len(rows) >= 5001:
        return result, None, "Transit query exceeded the complete-row budget."
    count, used = transit_summary(
        rows, candidate["station_id"], windows, candidate.get("transit_mode", "subway")
    )
    result["station_entries"] = count
    return (
        result,
        (
            ", ".join(used),
            retrieved,
            "Comparable historical hourly station entries, mean per shift. MTA publishes ridership weekly.",
        ),
        None if used else "No complete comparable station window.",
    )


def pedestrian_period(start, end):
    if start.date() != end.date():
        return None
    slot = (start.hour, start.minute, end.hour, end.minute)
    period = None
    if start.weekday() < 5:
        period = {(7, 0, 9, 0): "am", (16, 0, 19, 0): "pm"}.get(slot)
    elif start.weekday() == 5 and slot == (12, 0, 14, 0):
        period = "md"
    return period


def pedestrian(candidate, shift, start, end):
    period = pedestrian_period(start, end)
    if not period:
        return (
            {"pedestrian_count": None},
            None,
            "DOT samples weekday 7–9 am and 4–7 pm, and Saturday noon–2 pm.",
        )
    query = {
        "$where": f"within_circle(the_geom,{candidate['latitude']},{candidate['longitude']},250)",
        "$limit": 30,
    }
    rows, retrieved = get_json(DOT, query)
    samples = []
    for row in rows:
        coords = row["the_geom"]["coordinates"]
        dist = distance(
            candidate["latitude"], candidate["longitude"], coords[1], coords[0]
        )
        for key, value in row.items():
            match = re.fullmatch(r"(may|june|sept|oct)_?(\d\d)_?(am|pm|md|p_m)", key)
            if not match or match[3].replace("_", "") != period or value in (None, ""):
                continue
            month = {"may": 5, "june": 6, "sept": 9, "oct": 10}[match[1]]
            stamp = date(2000 + int(match[2]), month, 1)
            # Collection day is unknown. Use only fully elapsed collection months.
            if (
                start.date().replace(day=1) > stamp
                and (start.date() - stamp).days <= 370
            ):
                try:
                    samples.append(
                        (
                            stamp,
                            -dist,
                            int(number(value)),
                            row.get("street_nam", "DOT site"),
                        )
                    )
                except ValueError:
                    continue
    if not samples:
        return (
            {"pedestrian_count": None},
            None,
            "No recent matching DOT sample within 250 m.",
        )
    stamp, _, count, site = max(samples)
    return (
        {"pedestrian_count": count},
        (stamp.strftime("%Y-%m"), retrieved, f"{site}, sampled {period} period"),
        None,
    )


def listing_summary(rows, cuisine, start):
    latest = {}
    for row in rows:
        stamp = date.fromisoformat(row["inspection_date"][:10])
        if not 0 <= (start.date() - stamp).days <= 548:
            continue
        key = row["camis"]
        if (
            not key
            or key in latest
            and latest[key]["inspection_date"] > row["inspection_date"]
        ):
            continue
        if key in latest and latest[key]["inspection_date"] == row["inspection_date"]:
            if "closed by dohmh" in latest[key].get("action", "").lower():
                continue
        latest[key] = row
    if not latest:
        return {
            "fixed_listings": None,
            "cuisine_listings": None,
            "closed_listings": None,
            "food_categories": {},
        }, None
    active = [
        r
        for r in latest.values()
        if "closed by dohmh" not in r.get("action", "").lower()
    ]
    categories = defaultdict(int)
    for row in active:
        categories[row.get("cuisine_description") or "Unspecified"] += 1
    matched = (
        None
        if "Unspecified" in categories
        else sum(v for k, v in categories.items() if k.casefold() == cuisine.casefold())
    )
    return {
        "fixed_listings": len(active),
        "cuisine_listings": matched,
        "closed_listings": len(latest) - len(active),
        "food_categories": dict(sorted(categories.items())),
    }, max(r["inspection_date"] for r in latest.values())


def listings(candidate, shift, start, end):
    anchor = min(start.date(), datetime.now(NY).date())
    where = (
        f"within_circle(location,{candidate['latitude']},{candidate['longitude']},{MARKET_RADIUS_M}) AND "
        f"inspection_date >= '{(anchor - timedelta(days=548)).isoformat()}' AND inspection_date < '{(anchor + timedelta(days=1)).isoformat()}'"
    )
    rows, retrieved = get_json(
        DOHMH,
        {
            "$select": "distinct camis,cuisine_description,inspection_date,action",
            "$where": where,
            "$limit": 2001,
        },
    )
    if len(rows) >= 2001:
        return {}, None, "Restaurant query exceeded the complete-list budget."
    values, stamp = listing_summary(rows, shift["cuisine"], start)
    return (
        values,
        (
            stamp,
            retrieved,
            "Establishments within 250 m, latest inspection per CAMIS; opening hours unknown",
        ),
        None if stamp else "No recent restaurant listings returned.",
    )


def weather(candidate, shift, start, end):
    point = f"{NWS}/points/{candidate['latitude']:.4f},{candidate['longitude']:.4f}"
    grid, _ = get_json(point)
    hourly = grid["properties"]["forecastHourly"]
    if not re.fullmatch(
        r"https://api\.weather\.gov/gridpoints/[A-Z]{3}/\d+,\d+/forecast/hourly", hourly
    ):
        raise ValueError("Unknown forecast link")
    response, retrieved = get_json(hourly)
    r = response["properties"]
    issued = datetime.fromisoformat(r["updateTime"].replace("Z", "+00:00"))
    if datetime.now(timezone.utc) - issued > timedelta(hours=18):
        return {}, None, "Forecast issuance is stale."
    periods = []
    for slot in r["periods"]:
        a, b = (datetime.fromisoformat(slot[key]) for key in ("startTime", "endTime"))
        if a < end and b > start:
            periods.append((a, b, slot))
    periods.sort(key=lambda x: x[0])
    if (
        not periods
        or periods[0][0] > start
        or periods[-1][1] < end
        or any(a[1] != b[0] for a, b in zip(periods, periods[1:]))
    ):
        return {}, None, "NWS forecast does not cover the full shift."
    probabilities = [
        number(slot["probabilityOfPrecipitation"]["value"]) for _, _, slot in periods
    ]
    if max(probabilities) > 100:
        raise ValueError("Invalid precipitation probability")
    return (
        {
            "weather": periods[0][2]["shortForecast"],
            "precipitation_pct": max(probabilities),
        },
        (
            f"{periods[0][0].isoformat()}/{periods[-1][1].isoformat()}",
            retrieved,
            f"NWS hourly forecast issued {issued.isoformat()}",
        ),
        None,
    )


PROVIDERS = {
    "transit": (transit, MTA, "MTA Subway Hourly Ridership", "proxy"),
    "pedestrian": (pedestrian, DOT, "NYC DOT Pedestrian Counts", "measurement"),
    "listings": (listings, DOHMH, "NYC Health Restaurant Inspections", "listing"),
    "weather": (weather, NWS, "National Weather Service", "proxy"),
}


def collect_live(candidates, shift, start, end):
    futures = {
        (c["id"], k): _executor.submit(partial(fn, c, shift, start, end))
        for c in candidates
        for k, (fn, *_) in PROVIDERS.items()
    }
    fetched = {}
    for key, future in futures.items():
        try:
            fetched[key] = future.result()
        except (
            OSError,
            HTTPException,
            ValueError,
            KeyError,
            TypeError,
            OverflowError,
            IndexError,
        ):
            fetched[key] = (
                {},
                None,
                "Source unavailable or returned an unsupported response.",
            )
    return fetched
