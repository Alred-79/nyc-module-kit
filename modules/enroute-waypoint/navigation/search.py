"""Route-aware business search: the pipeline behind Ask and Discover.

municipal records + Google Places -> match and deduplicate -> drop known chains, closed places
and grades below the minimum -> cheap straight-line shortlist -> real walking detours from the
Routes API -> enforce the detour limit -> rank -> at most three (Ask) or five (Discover).

Modes:
  nyc      route inside NYC: DOHMH inspection data plus Google Places and Routes
  local    route outside NYC: Google Places and Routes only; municipal fields "not_applicable"
  osm      no Google key: walking route from OpenStreetMap (osrm.py), everything else as offline;
           if that server fails, the route is the offline one
  offline  no network: saved DOHMH snapshot + simulated places + straight-line times, all labelled
           source="simulated"
Set NAV_MODE to force one; the default "auto" picks osm when GOOGLE_MAPS_API_KEY is unset.
"""
import json
import logging
import os

from . import chains, detour, geo, municipal, osrm, places, routing
from .http import HttpError

log = logging.getLogger(__name__)
MODE_NYC, MODE_LOCAL, MODE_OSM, MODE_OFFLINE = "nyc", "local", "osm", "offline"
SIMULATED = "simulated"
HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(os.path.dirname(HERE), "fixtures")
DOHMH_FIXTURE = os.path.join(FIXTURES, "dohmh_flatiron_union_sq.json")
PLACES_FIXTURE = os.path.join(FIXTURES, "places_simulated.json")
# The one offline walk with written steps, so See can be shown without a Google key. Every step says it is a demo.
DEMO_START, DEMO_END, DEMO_RADIUS_M = (40.7359, -73.9911), (40.7420, -73.9877), 100  # Union Sq -> Madison Sq Park
DEMO_STEPS = ("Head north on Broadway (demo directions)", "Arrive: Madison Square Park (demo directions)")
MAX_QUERIES = 3          # Discover: at most three categories per trigger (one Places call each)


def choose_mode(origin, destination, env=None):
    env = os.environ if env is None else env
    forced = (env.get("NAV_MODE") or "auto").lower()
    if forced in (MODE_NYC, MODE_LOCAL, MODE_OSM, MODE_OFFLINE):
        return forced
    if not env.get("GOOGLE_MAPS_API_KEY"):
        return MODE_OSM
    return MODE_NYC if geo.in_nyc(origin) and geo.in_nyc(destination) else MODE_LOCAL


def text_query(query=None, cuisine=None, category=None):
    """'thai' + 'restaurant' -> 'thai restaurant'; words already present are not repeated."""
    words = []
    for part in (cuisine, category or query or "restaurant"):
        for w in (part or "").split():
            if w.casefold() not in (x.casefold() for x in words):
                words.append(w)
    return " ".join(words)


# --- services: the only parts that touch the network ------------------------------------------

class LiveServices:
    def __init__(self, http=None, key=None):
        self.http, self.key = http, key

    def route(self, origin, destination, stops=()):
        return routing.compute_route(origin, destination, stops, http=self.http, key=self.key)

    def legs(self, origin, destination, stops):
        return routing.walking_legs(origin, destination, stops, http=self.http, key=self.key)

    def places(self, text, encoded_polyline):
        return places.search(text, encoded_polyline, http=self.http, key=self.key)

    def dohmh_corridor(self, path, cuisine):
        return municipal.fetch_corridor(path, cuisine, http=self.http, fetched_at=_today())

    def dohmh_near(self, points):
        return municipal.fetch_near(points, http=self.http, fetched_at=_today())


class OfflineServices:
    """Fixture-backed stand-ins. Times are straight-line estimates, not real walking routes."""

    def __init__(self, dohmh_fixture=DOHMH_FIXTURE, places_fixture=PLACES_FIXTURE):
        with open(dohmh_fixture, encoding="utf-8") as f:
            snap = json.load(f)
        self.records = municipal.parse_records(snap["rows"], fetched_at=snap.get("fetched_at"))
        with open(places_fixture, encoding="utf-8") as f:
            self.sim_places = json.load(f)["places"]

    @staticmethod
    def _seconds(a, b):
        return int(geo.haversine_m(a, b) * geo.STREET_GRID_FACTOR / geo.WALKING_SPEED_MPS)

    def route(self, origin, destination, stops=()):
        pts = [origin, *stops, destination]
        dist = sum(geo.haversine_m(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        steps, details = ["Simulated route (offline test data): no real directions available"], []
        if (geo.haversine_m(origin, DEMO_START) <= DEMO_RADIUS_M
                and geo.haversine_m(destination, DEMO_END) <= DEMO_RADIUS_M):
            start, end = ({"lat": p[0], "lng": p[1]} for p in (origin, destination))
            steps = list(DEMO_STEPS)
            details = [{"instruction": steps[0], "distance_meters": int(dist * geo.STREET_GRID_FACTOR),
                        "start": start, "end": end},
                       {"instruction": steps[1], "distance_meters": 0, "start": end, "end": end}]
        return {"origin": {"lat": origin[0], "lng": origin[1]},
                "destination": {"lat": destination[0], "lng": destination[1]},
                "stops": [{"lat": s[0], "lng": s[1]} for s in stops],
                "duration_seconds": int(dist * geo.STREET_GRID_FACTOR / geo.WALKING_SPEED_MPS),
                "distance_meters": int(dist * geo.STREET_GRID_FACTOR),
                "polyline": geo.encode_polyline(pts),
                "steps": steps, "step_details": details, "source": SIMULATED}

    def legs(self, origin, destination, stops):
        return (self._seconds(origin, destination),
                [(self._seconds(origin, s), self._seconds(s, destination)) for s in stops])

    def places(self, text, encoded_polyline):
        words = set(text.casefold().split())
        out = []
        for p in self.sim_places:
            cats = {c.casefold() for c in p["categories"]}
            if text.casefold() in cats or words & {w for c in cats for w in c.split()} - {"store", "local"}:
                out.append({"place_id": p["place_id"], "name": p["name"], "lat": p["lat"], "lng": p["lng"],
                            "rating": None, "user_rating_count": None, "open_now": None,
                            "primary_type": p.get("primary_type"), "address": None, "source": SIMULATED})
        return out

    def dohmh_corridor(self, path, cuisine):
        wanted = municipal.dohmh_cuisines(cuisine)
        recs = [r for r in self.records if not wanted or r["cuisine"] in wanted]
        return municipal.within_corridor(recs, path)

    def dohmh_near(self, points):
        return [r for r in self.records
                if any(geo.haversine_m(pt, (r["lat"], r["lng"])) <= municipal.MATCH_RADIUS_M for pt in points)]


class OsmServices(OfflineServices):
    """A real walking route; places and detour times stay the offline stand-ins, so searches never call the server."""

    def __init__(self, http=None):
        super().__init__()
        self.http = http

    def route(self, origin, destination, stops=()):
        try:
            return osrm.compute_route(origin, destination, stops, http=self.http)
        except (HttpError, routing.RoutingError, OSError, ValueError) as problem:
            # Not the message: an OSRM address contains the walker's start and destination.
            log.warning("OpenStreetMap route unavailable (%s); using a simulated one", type(problem).__name__)
            return super().route(origin, destination, stops)


def _today():
    import datetime
    return datetime.date.today().isoformat()


def services_for(mode):
    return {MODE_OFFLINE: OfflineServices, MODE_OSM: OsmServices}.get(mode, LiveServices)()


# --- pure merge and filter --------------------------------------------------------------------

def _municipal_fields(rec, status_if_missing):
    if rec is None:
        return {"municipal_data_available": False, "inspection_status": status_if_missing,
                "inspection_grade": None, "inspection_date": None, "municipal_source": None}
    return {"municipal_data_available": True, "inspection_status": rec["inspection_status"],
            "inspection_grade": rec["inspection_grade"], "inspection_date": rec["inspection_date"],
            "municipal_source": f"{rec['source']}, fetched {rec.get('fetched_at') or 'unknown'}"}


def merge(google_places, records, *, category, cuisine, status_if_missing, include_unmatched_records, offline,
          match_records=None):
    """One candidate per business. Google places get the DOHMH record they match (name + within
    100 m) from match_records (default: records); DOHMH-only records from `records` are added
    when the search was for a mapped cuisine."""
    match_records = records if match_records is None else match_records
    out, seen_ids, used_camis = [], set(), set()
    for p in google_places:
        if p["place_id"] in seen_ids:
            continue
        rec = municipal.match_record(p["name"], p["lat"], p["lng"], match_records) if match_records else None
        if rec is not None:
            if rec["camis"] in used_camis:
                continue   # two Google listings for one restaurant; keep the first
            used_camis.add(rec["camis"])
        seen_ids.add(p["place_id"])
        source = SIMULATED if offline else ("nyc-dohmh+google-places" if rec else "google-places")
        out.append({**p, "category": category, "cuisine": (rec or {}).get("cuisine") or cuisine,
                    **_municipal_fields(rec, status_if_missing), "source": source})
    if include_unmatched_records:
        for rec in records:
            if rec["camis"] in used_camis:
                continue
            used_camis.add(rec["camis"])
            out.append({"place_id": f"dohmh:{rec['camis']}", "name": rec["name"], "lat": rec["lat"],
                        "lng": rec["lng"], "address": rec["address"], "rating": None,
                        "user_rating_count": None, "open_now": None, "primary_type": None,
                        "category": category, "cuisine": rec["cuisine"], **_municipal_fields(rec, None),
                        "source": SIMULATED if offline else "nyc-dohmh"})
    for c in out:
        c["is_known_chain"] = chains.is_known_chain(c["name"])
    return out


def qualifies(c, exclude_chains, min_inspection_grade):
    if exclude_chains and c["is_known_chain"]:
        return False
    return detour.grade_meets(c.get("inspection_grade"), min_inspection_grade)


OUTPUT_FIELDS = ("place_id", "name", "lat", "lng", "address", "category", "cuisine", "rating",
                 "user_rating_count", "open_now", "detour_seconds", "is_known_chain",
                 "municipal_data_available", "inspection_status", "inspection_grade", "inspection_date",
                 "municipal_source", "source")


# --- the pipeline -----------------------------------------------------------------------------

def find_along_route(origin, destination, searches, *, services, mode, route=None,
                     max_detour_seconds=detour.DEFAULT_MAX_DETOUR_SECONDS, exclude_chains=True,
                     min_inspection_grade=None, limit=detour.MAX_RESULTS):
    """searches: list of {"query", "cuisine", "category"} (Ask sends one; Discover up to three).

    Returns {"candidates": [...], "route": route, "mode": mode, "notes": [...]}.
    Every candidate has passed the detour limit using real routing times (or labelled
    simulated estimates in offline mode)."""
    notes = []
    route = route or services.route(origin, destination)
    path = geo.decode_polyline(route["polyline"]) if route.get("polyline") else [origin, destination]
    offline = mode in (MODE_OFFLINE, MODE_OSM)
    pool = []
    for s in searches[:MAX_QUERIES]:
        cuisine, category = s.get("cuisine"), s.get("category") or s.get("query") or s.get("cuisine") or "place"
        if not cuisine and municipal.dohmh_cuisines(category):
            cuisine = category   # Discover's "independent cafe" -> DOHMH Coffee/Tea
        food = municipal.is_food_request(s.get("query"), cuisine, s.get("category"))
        use_dohmh = mode in (MODE_NYC, MODE_OSM, MODE_OFFLINE) and food and geo.in_nyc(origin)
        records, status_if_missing = [], "not_applicable"
        if use_dohmh:
            try:
                records = services.dohmh_corridor(path, cuisine)
                status_if_missing = "no_record"
            except HttpError as err:
                notes.append(f"NYC inspection data unavailable ({err.status}); grades not shown")
                status_if_missing = "unavailable"
        google = services.places(text_query(s.get("query"), cuisine, s.get("category")), route.get("polyline"))
        match_pool = list(records)
        if status_if_missing == "no_record":
            # Before calling a Google place "no_record", look right where it is, any cuisine.
            unmatched = [(p["lat"], p["lng"]) for p in google
                         if not municipal.match_record(p["name"], p["lat"], p["lng"], records)]
            if unmatched:
                try:
                    known = {r["camis"] for r in records}
                    match_pool += [r for r in services.dohmh_near(unmatched) if r["camis"] not in known]
                except HttpError as err:
                    notes.append(f"NYC inspection data partly unavailable ({err.status})")
                    status_if_missing = "unavailable"
        # For a plain "restaurant", unrated city records only fill in when the place search found nothing.
        add_records = bool(municipal.dohmh_cuisines(cuisine)) and not (google and municipal.is_any_restaurant(cuisine))
        pool += merge(google, records, category=category, cuisine=cuisine, status_if_missing=status_if_missing,
                      include_unmatched_records=add_records, offline=offline,
                      match_records=match_pool)

    seen, unique = set(), []
    for c in pool:
        if c["place_id"] not in seen:
            seen.add(c["place_id"])
            unique.append(c)
    eligible = [c for c in unique if qualifies(c, exclude_chains, min_inspection_grade)]
    if min_inspection_grade and len(eligible) < len(unique):
        notes.append("places without a DOHMH letter grade were left out because a minimum grade was asked")
    short = detour.shortlist(eligible, origin, destination, max_detour_seconds)
    if not short:
        return {"candidates": [], "route": route, "mode": mode, "notes": notes}

    direct, legs = services.legs(origin, destination, [(c["lat"], c["lng"]) for c in short])
    if direct is None:
        direct = route.get("duration_seconds")
    if direct is None:
        notes.append("walking time to the destination unavailable; no detours computed")
        return {"candidates": [], "route": route, "mode": mode, "notes": notes}
    within = detour.apply_detours(short, direct, {c["place_id"]: leg for c, leg in zip(short, legs)},
                                  max_detour_seconds)
    ranked = detour.rank(within, limit)
    return {"candidates": [{k: c.get(k) for k in OUTPUT_FIELDS} for c in ranked],
            "route": route, "mode": mode, "notes": notes}
