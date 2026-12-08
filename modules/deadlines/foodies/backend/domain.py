"""Foodies's versioned, deterministic decision rules."""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from http.client import HTTPException
from pathlib import Path
from statistics import mean

from . import adapters, economics

FILES = Path(__file__).parent / "fixtures"
CATALOG = json.loads((FILES / "catalog.json").read_text())
LUNCH = json.loads((FILES / "service-window.json").read_text())
DINNER = json.loads((FILES / "dinner-window.json").read_text())
WEIGHTS = {"traffic": 0.45, "competition": 0.30, "cuisine": 0.15, "weather": 0.10}
VERSION = "cohort-v1"
REVIEWED = "2026-12-07T23:04:00Z"
BASE = "https://www.nyc.gov/assets/doh/downloads/pdf/"
RULE_FILES = {
    "restricted-streets": (
        "Mobile Food Vending Restricted Streets Guide",
        "permit/mfv_restricted_streets.pdf",
        "pp. 1–2, Fifth Avenue and Jay Street rows",
        "77937f2e80742bbd03e83d4ba2606786822efe8d68a6278fd72a219c95a1eda3",
    ),
    "article89": (
        "NYC Health Code Article 89",
        "about/healthcode/health-code-article89.pdf",
        "§89.23(f), p. 9",
        "c35ef85da5dcd224cbdf2cb1e1f47a0a4bf922b1aa531bebfc4166cb29e27dcd",
    ),
    "worksheet": (
        "NYC Health mobile vending self-inspection worksheet",
        "rii/mfv-self-inspection-worksheet.pdf",
        "Finding 5D, p. 3",
        "278b8e97aadff7b177478e6d8126fcf8a63d1ba59efbb906aa1f7f698697c662",
    ),
    "scoring-guide": (
        "NYC Health mobile vending inspection scoring parameters",
        "rii/mobile-food-vending-inspection-scoring-parameters-guide-to-conditions.pdf",
        "Finding 5D, p. 8",
        "5c397fed92f563be0776cc7b952193aecb541de4826bdd27d03c746139ab2002",
    ),
}
HEALTH = "https://www.nyc.gov/site/doh/business/food-operators/mobile-and-temporary-food-vendors.page"
MAP = "https://a816-dohbesp.nyc.gov/IndicatorPublic/mobilefoodvending/"
AREAS = {c["area"].casefold(): c["area"] for c in CATALOG}
BOROUGHS = {c["borough"].casefold(): c["borough"] for c in CATALOG}
CENTER = {
    a: (
        mean(c["latitude"] for c in CATALOG if c["area"] == a),
        mean(c["longitude"] for c in CATALOG if c["area"] == a),
    )
    for a in AREAS.values()
}
CENTER["Midtown"] = (40.7527, -73.9819)


def valid_candidate_id(value):
    return isinstance(value, str) and (
        any(value == c["id"] for c in CATALOG)
        or bool(re.fullmatch(r"mta-complex-[1-9][0-9]{0,5}", value))
    )


def evidence(
    id,
    source,
    url,
    observed_at,
    retrieved_at,
    scope,
    section,
    kind,
    freshness,
    version=None,
):
    return dict(
        id=id,
        source=source,
        url=url,
        record_id=id,
        observed_at=observed_at,
        retrieved_at=retrieved_at,
        scope=scope,
        section=section,
        kind=kind,
        evidence_kind=kind,
        freshness=freshness,
        version=version or "pilot-v1",
        effective_date=None,
    )


def rule_source(key, section_override=None):
    title, path, section, digest = RULE_FILES[key]
    return evidence(
        key,
        title,
        BASE + path,
        None,
        REVIEWED,
        "NYC mobile food vending",
        section_override or section,
        "rule",
        "reviewed_snapshot",
        digest,
    )


def shift_window(shift):
    try:
        day = date.fromisoformat(shift["date"])
        if not 2000 <= day.year <= 2100:
            raise ValueError
        if not all(
            re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", shift[k])
            for k in ("start_time", "end_time")
        ):
            raise ValueError
        a, b = (time.fromisoformat(shift[k]) for k in ("start_time", "end_time"))
        start = datetime.combine(day, a, adapters.NY)
        end = datetime.combine(day + timedelta(days=b < a), b, adapters.NY)
    except (KeyError, ValueError, TypeError, OverflowError):
        raise ValueError("Enter a valid date and two 24-hour times.") from None
    for point in (start, end):
        if point.replace(fold=0).utcoffset() != point.replace(fold=1).utcoffset():
            raise ValueError(
                "Choose an unambiguous local time outside the daylight-saving clock change."
            )
    if (
        not timedelta(0)
        < end.astimezone(timezone.utc) - start.astimezone(timezone.utc)
        <= timedelta(hours=16)
    ):
        raise ValueError(
            "The service window must last more than zero and at most 16 hours."
        )
    return start, end


def validate_shift(raw):
    shift = dict(raw)
    for k, default in (
        ("area", "Midtown"),
        ("permit_borough", "Unknown"),
        ("permit_category", "Unknown"),
        ("price_band", ""),
        ("vehicle", ""),
        ("menu", ""),
        ("timezone", "America/New_York"),
    ):
        shift[k] = shift.get(k) or default
    for key in (
        "area",
        "permit_borough",
        "permit_category",
        "price_band",
        "vehicle",
        "menu",
        "cuisine",
        "timezone",
    ):
        value = shift.get(key)
        if not isinstance(value, str) or len(value) > (500 if key == "menu" else 100):
            raise ValueError(f"Invalid {key}.")
        shift[key] = value.strip()
    if (
        not shift["cuisine"]
        or not shift["area"]
        or shift["timezone"] != "America/New_York"
    ):
        raise ValueError("Provide an area and cuisine in America/New_York.")
    shift["area"] = AREAS.get(shift["area"].casefold(), shift["area"])
    radius = shift.setdefault("radius_m", 1000)
    if type(radius) is not int or not 100 <= radius <= 3000:
        raise ValueError("Radius must be an integer between 100 and 3000 meters.")
    coords = (shift.get("latitude"), shift.get("longitude"))
    if coords != (None, None) and not all(
        type(v) in (int, float) and lo <= v <= hi
        for v, lo, hi in zip(coords, (40.49, -74.26), (40.92, -73.70))
    ):
        raise ValueError("Enter a paired latitude and longitude in NYC.")
    sales = shift.get("past_sales") or []
    if not isinstance(sales, list) or len(sales) > 30:
        raise ValueError("Provide up to 30 consented aggregate shifts.")
    for sale in sales:
        if (
            not isinstance(sale, dict)
            or sale.get("consented") is not True
            or not valid_candidate_id(sale.get("candidate_id"))
        ):
            raise ValueError("Sales require consent and a valid location identifier.")
        if (
            not isinstance(sale.get("cuisine"), str)
            or len(sale["cuisine"]) > 100
            or type(sale.get("units_sold")) is not int
            or not 0 <= sale["units_sold"] <= 100000
            or type(sale.get("service_hours")) not in (int, float)
            or not 0 < sale["service_hours"] <= 24
        ):
            raise ValueError("Invalid aggregate shift totals.")
        try:
            date.fromisoformat(sale["date"])
        except (ValueError, TypeError, KeyError):
            raise ValueError("Invalid aggregate shift date.") from None
    shift["sales_scenario"] = economics.validate_scenario(shift.get("sales_scenario"))
    shift_window(shift)
    return shift


def get_candidates(shift):
    center = (shift.get("latitude"), shift.get("longitude"))
    if center == (None, None):
        center = CENTER.get(shift["area"])
    if not center:
        return []
    return [
        c
        for c in CATALOG
        if c["area"] == shift["area"]
        and adapters.distance(*center, c["latitude"], c["longitude"])
        <= shift["radius_m"]
    ]


def discover_candidates(shift):
    center = (
        (shift["latitude"], shift["longitude"])
        if shift.get("latitude") is not None
        else CENTER.get(shift["area"])
    )
    radius = shift["radius_m"]
    coverage = dict(
        source="MTA Subway Stations and Complexes",
        source_url=adapters.STATIONS_PAGE,
        retrieved_at=None,
        checked_at=adapters.now_iso(),
        radius_m=radius,
        center={"latitude": center[0], "longitude": center[1]} if center else None,
    )
    if not center:
        return [], dict(
            coverage,
            status="center_required",
            detail="Choose a named center or provide NYC coordinates.",
        )
    failed = False
    try:
        sites, coverage["retrieved_at"] = adapters.nearby_stations(center, radius)
    except (
        OSError,
        HTTPException,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        OverflowError,
    ):
        failed, sites = True, []
    candidates = [dict(site, area=shift["area"]) for site in sites]
    represented = {site["station_id"] for site in sites if site["station_id"]}
    if len(candidates) < 3:
        reviewed = [
            (adapters.distance(*center, c["latitude"], c["longitude"]), c)
            for c in CATALOG
            if not c["station_id"] or c["station_id"] not in represented
        ]
        for meters, site in sorted(reviewed, key=lambda item: (item[0], item[1]["id"])):
            if meters > radius or len(candidates) == 3:
                break
            candidates.append(
                dict(
                    site,
                    discovery_source="reviewed_catalog",
                    distance_m=round(meters),
                    routes=[],
                )
            )
    if failed:
        status = "fallback" if candidates else "unavailable"
        detail = "Station catalog unavailable. " + (
            "Showing reviewed streets inside the radius."
            if candidates
            else "No reviewed streets match this radius."
        )
    elif not sites:
        status = "reviewed_only" if candidates else "empty"
        detail = "No station centers matched this radius. " + (
            "Showing nearby reviewed streets."
            if candidates
            else "Move the center or widen the radius to scout another area."
        )
    else:
        status = "mixed" if len(candidates) > len(sites) else "live"
        noun = "area" if len(sites) == 1 else "areas"
        detail = (
            f"Showing {len(sites)} nearby station {noun} from the current MTA catalog."
        )
        if status == "mixed":
            detail += " Reviewed streets fill the remaining places."
    return candidates, dict(
        coverage,
        status=status,
        detail=detail,
        cadence="MTA updates station locations as needed and publishes hourly ridership estimates weekly.",
    )


def evaluate_restrictions(candidate, shift, start, end):
    scope = shift["permit_borough"].casefold()
    conflicts = []
    if scope in BOROUGHS and BOROUGHS[scope] != candidate["borough"]:
        conflicts.append(
            f"Your reported {BOROUGHS[scope]} permit area excludes this {candidate['borough']} site."
        )
    if (
        scope in ("outside manhattan", "all except manhattan", "non-manhattan")
        and candidate["borough"] == "Manhattan"
    ):
        conflicts.append("Your reported permit scope excludes Manhattan.")
    # Rows use local clock time; intersect half-open intervals even when the shift crosses midnight.
    periods = {
        "fifth-avenue": (
            8,
            19,
            {0, 1, 2, 3, 4, 5},
            "Fifth Ave from 32nd to 47th, Mon–Sat 8 am–7 pm",
        ),
        "jay-street": (
            6,
            19,
            set(range(7)),
            "Jay St from Fulton to Tillary, daily 6 am–7 pm",
        ),
    }

    def active_restriction(id):
        if id not in periods:
            return None
        lo, hi, days, description = periods[id]
        for day in {start.date(), end.date()}:
            if (
                day.weekday() in days
                and start < datetime.combine(day, time(hi), adapters.NY)
                and end > datetime.combine(day, time(lo), adapters.NY)
            ):
                return description
        return None

    own = active_restriction(candidate["id"])
    if own:
        conflicts.append("Shift overlaps a documented restriction. " + own + ".")
    if conflicts:
        return "blocked", conflicts
    checks = [
        "Check the official map, your permit conditions, current signs, and curb clearance on site."
    ]
    if candidate.get("discovery_source") == "official_station":
        checks.insert(
            0,
            "Station coordinates mark a scouting area. Select an actual curb and verify its vending rules.",
        )
        for street in CATALOG:
            note = active_restriction(street["id"])
            if (
                note
                and adapters.distance(
                    candidate["latitude"],
                    candidate["longitude"],
                    street["latitude"],
                    street["longitude"],
                )
                <= 350
            ):
                checks.insert(
                    0,
                    "A nearby reviewed street has a restriction during this shift. "
                    + note
                    + ".",
                )
    return "needs_review", checks


def fixture_data(candidate, shift, start, end, replay):
    raw = dict(zip(replay["fields"], replay["rows"][candidate["id"]]))
    fields = {}
    date_match = start.date() == date(2026, 12, 8)
    slot = [
        datetime.fromisoformat(t).time() for t in replay["forecast_window"].split("/")
    ]
    slot_match = [start.time(), end.time()] == slot
    hist_ok = (
        slot_match
        and start.weekday() == 1
        and 0 < (start.date() - date(2026, 12, 1)).days <= 90
    )
    fixed_ok = 0 <= (start.date() - date(2026, 12, 1)).days <= 548

    def part(key, values, stamp, section, ok):
        fields[key] = (
            values if ok else {},
            (stamp, replay["retrieved_at"], section) if ok else None,
            None
            if ok
            else "Replay has no comparable " + key + " observation for this window.",
        )

    part(
        "transit",
        {"station_entries": raw["station_entries"]},
        replay["station_window"],
        "Synthetic historical subway entries for a comparable Tuesday",
        hist_ok and candidate["station_id"] is not None,
    )
    part(
        "pedestrian",
        {"pedestrian_count": raw["pedestrian_count"]},
        replay["station_window"],
        f"Synthetic manual pedestrian sample for the site, {slot[0]:%H:%M}–{slot[1]:%H:%M}",
        hist_ok and raw["pedestrian_count"] is not None,
    )
    fields["listings"] = (
        {
            "fixed_listings": raw["fixed_listings"],
            "mobile_listings": raw["mobile_listings"],
            "cuisine_listings": raw["vegetarian_listings"]
            if shift["cuisine"].casefold() == "vegetarian"
            else None,
            "food_categories": {
                "Vegetarian": raw["vegetarian_listings"],
                "Other or unspecified": raw["fixed_listings"]
                - raw["vegetarian_listings"],
            },
        }
        if fixed_ok
        else {},
        (
            replay["listings_date"],
            replay["retrieved_at"],
            "Synthetic listing inventory within 250 m; hours unknown",
        )
        if fixed_ok
        else None,
        None if fixed_ok else "Listing snapshot falls outside the usable time window.",
    )
    part(
        "weather",
        {
            "weather": replay.get("weather", "Cloudy"),
            "precipitation_pct": raw["precipitation_pct"],
        },
        replay["forecast_window"],
        "Synthetic hourly weather outlook",
        date_match and slot_match,
    )
    return fields


def current_observation(candidate_id, rows, start, end):
    valid = []
    for row in rows:
        if (
            row.get("candidate_id") != candidate_id
            or type(row.get("count")) is not int
            or not 0 <= row["count"] <= 200
        ):
            continue
        try:
            observed, expires = (
                datetime.fromisoformat(row[k].replace("Z", "+00:00"))
                for k in ("observed_at", "expires_at")
            )
            if (
                observed.tzinfo
                and expires.tzinfo
                and observed <= start
                and expires >= end
                and expires > start
                and expires - observed <= timedelta(hours=6)
            ):
                valid.append((observed, row))
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    if not valid:
        return None
    newest = max(stamp for stamp, row in valid)
    latest = [row for stamp, row in valid if stamp == newest]
    return latest[0] if len({row["count"] for row in latest}) == 1 else None


def normalized(value, cohort, inverse=False):
    if value is None:
        return None
    values = [n for n in cohort if n is not None]
    if not values:
        return None
    low, high = min(values), max(values)
    if low == high:
        return 50.0
    return round(100 * ((high - value if inverse else value - low) / (high - low)), 1)


def score_candidates(candidates):
    eligible = [c["raw"] for c in candidates if c["legal_status"] != "blocked"]
    for c in candidates:
        raw = c["raw"]
        values = dict.fromkeys(WEIGHTS)
        if c["legal_status"] != "blocked":

            def scale(k, inverse=False):
                return normalized(raw.get(k), [r.get(k) for r in eligible], inverse)

            traffic = [
                n
                for n in (scale("station_entries"), scale("pedestrian_count"))
                if n is not None
            ]
            values["traffic"] = (
                round(sum(traffic) / len(traffic), 1) if traffic else None
            )
            if raw["observed_trucks"] is not None and raw["fixed_listings"] is not None:
                values["competition"] = round(
                    (scale("observed_trucks", True) + scale("fixed_listings", True))
                    / 2,
                    1,
                )
            if (
                raw.get("sales_units_per_hour") is not None
                and raw["cuisine_listings"] is not None
            ):
                values["cuisine"] = round(
                    (scale("sales_units_per_hour") + scale("cuisine_listings", True))
                    / 2,
                    1,
                )
            # A single shared weather forecast is a neutral tie within this cohort.
            values["weather"] = scale("precipitation_pct", True)
        available = sum(WEIGHTS[k] for k in WEIGHTS if values[k] is not None)
        c["components"] = values
        c["score_coverage"] = round(available, 2)
        c["score"] = (
            round(
                sum(WEIGHTS[k] * v for k, v in values.items() if v is not None)
                / available,
                1,
            )
            if available
            else None
        )
        if c["legal_status"] == "blocked":
            c["ranking_status"] = "blocked"
            c["summary"] = c["restrictions"][0]
        elif available < 0.70 or values["traffic"] is None:
            c["ranking_status"] = "insufficient_data"
            c["summary"] = (
                "Exploratory comparison. Ranking requires a traffic signal and at least 70% evidence coverage."
            )
        else:
            c["ranking_status"] = "ranked"
            c["summary"] = (
                "Ranked on "
                + ", ".join(k for k, v in values.items() if v is not None)
                + ". Verify curb and permit conditions."
            )
    return sorted(
        candidates,
        key=lambda c: (
            {"ranked": 0, "insufficient_data": 1, "blocked": 2}[c["ranking_status"]],
            -c["score_coverage"],
            -(c["score"] or 0),
            c["id"],
        ),
    )


def recommend(shift, mode="fixture", observations=None):
    if mode not in ("fixture", "live"):
        raise ValueError("Unknown evidence mode.")
    supplied_scenario = shift.get("sales_scenario") is not None
    shift = validate_shift(shift)
    start, end = shift_window(shift)
    replay = DINNER if start.time() >= time(16, 45) else LUNCH
    catalog, discovery = (
        discover_candidates(shift) if mode == "live" else (get_candidates(shift), None)
    )
    now = adapters.now_iso()
    scenario = shift["sales_scenario"]
    sources = [
        evidence(
            "sales-scenario",
            "Editable sales scenario"
            if supplied_scenario
            else "Default sales scenario",
            None,
            None,
            now,
            shift["area"],
            f"Scenario assumes a ${scenario['average_ticket_usd']:g} average ticket, {scenario['capture_percent']:g}% capture and capacity of {scenario['max_orders_per_hour']:g} orders per hour. Capture has not been calibrated to customer purchases.",
            "proxy",
            "assumptions",
            economics.SCENARIO_VERSION,
        ),
        evidence(
            "catalog",
            "NYC street centerlines",
            "https://data.cityofnewyork.us/d/inkn-q76z",
            None,
            "2026-12-07",
            shift["area"],
            "Pilot area intersections and midblock points",
            "measurement",
            "reviewed_snapshot",
        ),
        rule_source("restricted-streets"),
        evidence(
            "vending-map",
            "NYC Health restricted streets map",
            MAP,
            None,
            REVIEWED,
            "NYC",
            "Map and permit-specific restrictions",
            "rule",
            "reviewed_snapshot",
        ),
        evidence(
            "permit",
            "Operator-reported permit scope",
            None,
            now,
            now,
            shift["permit_borough"],
            "Shift setup; verify against permit decal",
            "operator_report",
            "self_reported",
        ),
    ]
    fetched, transit_now = {}, None
    if mode == "live":
        from .transit_alerts import current_alerts

        with ThreadPoolExecutor(max_workers=1) as executor:
            pending = executor.submit(current_alerts, catalog)
            fetched = adapters.collect_live(catalog, shift, start, end)
            transit_now = pending.result()
    out = []
    discovery_failed = bool(discovery and discovery["status"] in ("unavailable", "fallback"))
    partial = discovery_failed or bool(
        transit_now and transit_now.get("status") == "unavailable" and any(c.get("routes") for c in catalog)
    )
    if discovery:
        sources.append(
            evidence(
                "discovery",
                discovery["source"],
                discovery["source_url"],
                None,
                discovery["retrieved_at"] or discovery["checked_at"],
                shift["area"],
                discovery["detail"],
                "listing",
                "unavailable" if discovery_failed else "reference",
                "5f5g-n3cz",
            )
        )
    for candidate in catalog:
        cid = candidate["id"]
        raw = dict.fromkeys(
            (
                "station_entries",
                "pedestrian_count",
                "fixed_listings",
                "mobile_listings",
                "observed_trucks",
                "weather",
                "precipitation_pct",
                "cuisine_listings",
            )
        )
        raw["food_categories"] = {}
        ids = ["catalog", "restricted-streets", "vending-map", "permit"]
        if candidate.get("discovery_source") == "official_station":
            ref = cid + "-location"
            location = evidence(
                ref,
                discovery["source"],
                adapters.STATIONS + "?complex_id=" + candidate["complex_id"],
                None,
                discovery["retrieved_at"],
                candidate["borough"],
                f"Station complex centroid. {candidate['distance_m']} m from the search center. Check the actual curb.",
                "listing",
                "reference",
                "5f5g-n3cz",
            )
            sources.append(dict(location, record_id=candidate["complex_id"]))
            ids[0] = ref
        if discovery:
            ids.append("discovery")
        field_refs = {}
        gaps = []
        fixture_fields = (
            fixture_data(candidate, shift, start, end, replay)
            if mode == "fixture"
            else {}
        )
        for group, (_, url, source, kind) in adapters.PROVIDERS.items():
            values, meta, gap = (
                fixture_fields[group] if mode == "fixture" else fetched[cid, group]
            )
            raw.update(values)
            if gap:
                if mode == "live" and (
                    not meta
                    and (
                        "unavailable" in gap
                        or "budget" in gap
                        or "issuance is stale" in gap
                    )
                ):
                    partial = True
                gaps.append(
                    f"{source if mode == 'live' else 'Synthetic ' + group + ' replay'}: {gap}"
                )
            if gap and not (meta and meta[0]):
                ref = f"{cid}-{group}-gap"
                ids.append(ref)
                sources.append(
                    evidence(
                        ref,
                        source if mode == "live" else "Synthetic " + group + " replay",
                        url if mode == "live" else None,
                        None,
                        now if mode == "live" else replay["retrieved_at"],
                        candidate["name"],
                        gap,
                        kind if mode == "live" else "fixture",
                        "unavailable",
                    )
                )
            if meta and meta[0]:
                observed_at, retrieved_at, section = meta
                ref = f"{cid}-{group}"
                if mode == "fixture":
                    source = "Synthetic " + group + " replay"
                    url = None
                    kind = "fixture"
                sources.append(
                    evidence(
                        ref,
                        source,
                        url,
                        observed_at,
                        retrieved_at,
                        candidate["name"],
                        section,
                        kind,
                        "replay" if mode == "fixture" else "within_window",
                        replay["version"] if mode == "fixture" else None,
                    )
                )
                ids.append(ref)
                field_refs.update({k: ref for k, v in values.items() if v is not None})
        sightings = list(observations or [])
        if mode == "fixture":
            synthetic = dict(zip(replay["fields"], replay["rows"][cid]))
            sightings.append(
                dict(
                    candidate_id=cid,
                    count=synthetic["observed_trucks"],
                    observed_at=replay["observation_at"],
                    expires_at=replay["observation_expires_at"],
                    fixture=True,
                )
            )
        sight = current_observation(cid, sightings, start, end)
        if sight:
            raw["observed_trucks"] = sight["count"]
            ref = f"{cid}-observation"
            field_refs["observed_trucks"] = ref
            sources.append(
                evidence(
                    ref,
                    "Synthetic curb observation"
                    if sight.get("fixture")
                    else "Voluntary aggregate observation",
                    None,
                    sight["observed_at"],
                    replay["retrieved_at"] if sight.get("fixture") else now,
                    candidate["name"],
                    "Expires " + sight["expires_at"],
                    "fixture" if sight.get("fixture") else "operator_report",
                    "replay" if sight.get("fixture") else "within_window",
                )
            )
            ids.append(ref)
        else:
            gaps.append("No truck observation remains applicable through this shift.")
        sales = [
            s
            for s in (shift.get("past_sales") or [])
            if s["candidate_id"] == cid
            and s["cuisine"].casefold() == shift["cuisine"].casefold()
            and 0 < (start.date() - date.fromisoformat(s["date"])).days <= 90
            and date.fromisoformat(s["date"]).weekday() == start.weekday()
        ]
        if sales:
            raw["sales_units_per_hour"] = round(
                sum(s["units_sold"] for s in sales)
                / sum(s["service_hours"] for s in sales),
                2,
            )
            ref = cid + "-sales"
            sources.append(
                evidence(
                    ref,
                    "Operator-reported aggregate sales",
                    None,
                    ", ".join(s["date"] for s in sales),
                    now,
                    candidate["name"],
                    "Same weekday and cuisine; daypart unverified",
                    "operator_report",
                    "self_reported",
                )
            )
            ids.append(ref)
            field_refs["sales_units_per_hour"] = ref
        else:
            gaps.append("Cuisine supply alone cannot establish customer demand.")
        gaps.append(
            "Opening hours are unknown. Check local signs and the space available for the unit."
        )
        if shift["permit_category"].casefold() not in ("", "unknown"):
            gaps.append(
                f"Confirm that your reported permit category ({shift['permit_category']}) covers this service."
            )

        status, restrictions = evaluate_restrictions(candidate, shift, start, end)
        out.append(
            dict(
                **candidate,
                legal_status=status,
                restrictions=restrictions,
                restriction_evidence_ids=[
                    "restricted-streets",
                    "vending-map",
                    "permit",
                ],
                raw=raw,
                gaps=gaps,
                evidence_ids=ids,
                field_evidence=field_refs,
            )
        )
    ranked = score_candidates(out)
    source_index = {s["id"]: s for s in sources}
    for site in ranked:
        traffic = economics.traffic_signal(site, source_index, start, end, mode)
        site["health"] = economics.location_health(site, traffic)
        site["sales_estimate"] = economics.sales_estimate(
            site, traffic, shift["sales_scenario"], start, end, mode
        )
        if "sales-scenario" in site["sales_estimate"]["evidence_ids"]:
            site["evidence_ids"].append("sales-scenario")
    count = sum(c["ranking_status"] == "ranked" for c in ranked)
    note = (
        f"{count} of {len(out)} sites meet ranking criteria within your radius."
        if out
        else "No pilot sites in this area and radius. Try a wider radius or another pilot neighborhood."
    )
    if discovery and not out:
        note = discovery["detail"]
    return dict(
        kind="recommendation",
        mode=mode,
        created_at=now,
        shift=shift,
        candidates=ranked,
        **({"discovery": discovery} if discovery else {}),
        **({"transit_now": transit_now} if transit_now is not None else {}),
        evidence=sources,
        partial=partial,
        score_version=VERSION,
        weights=WEIGHTS,
        cohort=shift["area"],
        summary=note,
        window={
            "start": start.isoformat(),
            "end": end.isoformat(),
            "timezone": "America/New_York",
        },
    )


QUESTIONS = [
    (
        "access",
        "Is the handwashing sink accessible and reserved for washing hands?",
        "Clear access to the handwashing sink and reserve it for handwashing.",
    ),
    (
        "water",
        "Does the sink supply hot and cold running water at adequate pressure?",
        "Check the water supply and restore hot and cold running water at adequate pressure.",
    ),
    (
        "supplies",
        "Are soap and an acceptable hand-drying method available?",
        "Stock soap and an acceptable hand-drying device or single-use towels.",
    ),
]


FINDINGS = {
    "5D": (
        "Handwashing facilities or supplies",
        QUESTIONS,
        {
            "access": "Sink access or use",
            "water": "Running water or pressure",
            "supplies": "Missing handwashing supplies",
        },
        3,
        8,
    ),
    "6D": (
        "Cleaning food-contact surfaces",
        [
            (
                "surfaces",
                "Have you identified every food-contact surface that could have been contaminated?",
                "Identify the affected surfaces and check each one for food residue.",
            ),
            (
                "cleaned",
                "Were those surfaces washed, rinsed and sanitized after the contamination risk?",
                "Wash, rinse and sanitize the affected food-contact surfaces.",
            ),
        ],
        {
            "surfaces": "Unidentified affected surfaces",
            "cleaned": "Missed cleaning after possible contamination",
        },
        4,
        10,
    ),
    "6F": (
        "Wiping cloth sanitation",
        [
            (
                "clean",
                "Are the wiping cloths clean?",
                "Replace soiled cloths with clean, sanitized cloths.",
            ),
            (
                "storage",
                "Are the cloths kept in sanitizing solution between uses?",
                "Store the wiping cloths in sanitizing solution between uses.",
            ),
            (
                "test",
                "Have you checked the sanitizing solution with a suitable test kit?",
                "Check the solution with a suitable test kit and record the result.",
            ),
        ],
        {
            "clean": "Soiled cloths",
            "storage": "Cloth storage",
            "test": "Unverified solution strength",
        },
        4,
        11,
    ),
}
TEXT_FINDINGS = {
    "handwashing": "5D",
    "handwashing sink": "5D",
    "hand wash facility": "5D",
    "no soap at handwashing sink": "5D",
    "wiping cloths": "6F",
    "soiled wiping cloths": "6F",
    "food contact surface cleaning": "6D",
}


def compliance(finding, mode="fixture"):
    now = adapters.now_iso()
    code = str(finding.get("code") or "").strip().upper()
    text = str(finding.get("text") or "").strip()
    confirmed = finding.get("confirmed") is True
    answers = finding.get("answers") or {}
    if not isinstance(answers, dict):
        raise ValueError("Answers must be keyed by question.")
    sources = [
        evidence(
            "health-handoff",
            "NYC Health mobile food vendors",
            HEALTH,
            None,
            REVIEWED,
            "NYC",
            "Health Code Regulations and Letter Grades",
            "rule",
            "reviewed_snapshot",
        )
    ]
    report = dict(
        kind="compliance",
        mode=mode,
        created_at=now,
        code=code,
        issue=text or code,
        questions=[],
        items=[],
        gaps=[],
        evidence=sources,
        possible_causes=[],
        status="needs_confirmation",
        answers={},
    )
    if code or text:
        sources.append(
            evidence(
                "operator-finding",
                "Operator-confirmed finding" if confirmed else "Unconfirmed finding",
                None,
                finding.get("date"),
                now,
                "Operator notice",
                "Manually entered or confirmed OCR fields",
                "operator_report",
                "self_reported",
            )
        )
        report["issue_evidence_ids"] = ["operator-finding"]
    if not confirmed:
        report["gaps"] = [
            "Confirm the finding code or the exact issue on the notice before continuing."
        ]
        return report
    lookup = code or TEXT_FINDINGS.get(text.casefold(), text.upper())
    lookup = lookup.removeprefix("0")
    if lookup == "5D+":
        lookup = "5D"
    if lookup not in FINDINGS:
        report.update(
            status="unknown",
            gaps=[
                "No reviewed rule matches the confirmed issue. Check the mobile-vending scoring guide with NYC Health."
            ],
        )
        sources.append(
            rule_source(
                "scoring-guide",
                "Mobile food vending scoring parameters; consult the finding code on the notice.",
            )
        )
        return report
    title, questions, causes, worksheet_page, guide_page = FINDINGS[lookup]
    sources.extend(
        [
            rule_source("worksheet", f"Finding {lookup}, p. {worksheet_page}"),
            rule_source("scoring-guide", f"Finding {lookup}, p. {guide_page}"),
        ]
    )
    rule_ids = ["worksheet", "scoring-guide"]
    if lookup == "5D":
        sources.append(rule_source("article89"))
        rule_ids.append("article89")
    report.update(
        code=lookup, issue=text or f"{title} ({lookup})", status="needs_answers"
    )
    pending = []
    for key, question, action in questions:
        report["questions"].append(dict(id=key, text=question))
        answer = str(answers.get(key, "")).strip().lower()
        if answer not in ("yes", "no", "unknown"):
            pending.append(key)
            continue
        report["answers"][key] = answer
        if answer == "no":
            report["possible_causes"].append(causes[key])
        if answer == "unknown":
            report["gaps"].append(question)
        report["items"].append(
            dict(
                id=key,
                text=action if answer == "no" else "Verify and record: " + question,
                complete=False,
                evidence_ids=rule_ids,
            )
        )
    if pending:
        report["items"] = []
        report["gaps"].append(
            "Answer each diagnostic question; choose unknown for facts you have not checked."
        )
    else:
        report["status"] = "checklist"
    return report
