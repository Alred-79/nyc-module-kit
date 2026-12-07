"""NYC DOHMH Restaurant Inspection Results (dataset 43nn-pn8j): fetch, deduplicate, match.

The dataset has one row per violation. We group by inspection in the query, then keep one
record per restaurant (CAMIS), with its latest letter grade and the date of that inspection.
Grades describe a past inspection, never current conditions; we always pass the date along.

inspection_status says what we actually know:
  graded             a letter grade A/B/C exists (inspection_date is that inspection's date)
  no_letter_grade    inspected, but no A/B/C yet (N, Z = pending, P = pending after closure)
  not_yet_inspected  in the dataset as a new establishment, no inspection yet
  no_record          we looked and found no matching DOHMH record (not proof it has none)
  not_applicable     outside NYC or not a food business; DOHMH was not consulted
"""
import os
import re
import threading
import time

from . import chains, geo
from .http import Http

DATASET_ID = "43nn-pn8j"
DATASET_URL = f"https://data.cityofnewyork.us/resource/{DATASET_ID}.json"
SOURCE_LABEL = f"NYC DOHMH Restaurant Inspection Results ({DATASET_ID})"
LETTER_GRADES = ("A", "B", "C")
NOT_INSPECTED_DATE = "1900-01-01"
CORRIDOR_HALF_WIDTH_M = 150
CIRCLE_SPACING_M = 200
MAX_CIRCLES = 40
ROW_LIMIT = 5000
MATCH_RADIUS_M = 100
CACHE_SECONDS = 600   # the dataset updates daily; NYC Open Data often returns 503, so don't ask twice

COLUMNS = ("camis", "dba", "cuisine_description", "building", "street", "boro", "zipcode",
           "latitude", "longitude", "inspection_date", "grade", "grade_date")

# User words -> DOHMH cuisine_description values. Anything else falls back to a substring
# match against KNOWN_DOHMH_CUISINES; no match means "do not filter by cuisine in DOHMH".
CUISINE_ALIASES = {
    "pizza": ["Pizza"],
    "coffee": ["Coffee/Tea"], "cafe": ["Coffee/Tea"], "tea": ["Coffee/Tea"],
    "independent cafe": ["Coffee/Tea"], "dessert cafe": ["Bakery Products/Desserts", "Coffee/Tea"],
    "bakery": ["Bakery Products/Desserts"], "dessert": ["Bakery Products/Desserts", "Frozen Desserts"],
    "ice cream": ["Frozen Desserts"], "donut": ["Donuts"], "donuts": ["Donuts"],
    "chinese": ["Chinese", "Chinese/Japanese", "Chinese/Cuban"],
    "japanese": ["Japanese", "Chinese/Japanese"], "sushi": ["Japanese", "Chinese/Japanese"],
    "ramen": ["Japanese"], "mexican": ["Mexican", "Tex-Mex"], "tacos": ["Mexican", "Tex-Mex"],
    "taco": ["Mexican", "Tex-Mex"],
    "burger": ["Hamburgers"], "burgers": ["Hamburgers"], "bagel": ["Bagels/Pretzels"],
    "bagels": ["Bagels/Pretzels"],
    "sandwich": ["Sandwiches", "Sandwiches/Salads/Mixed Buffet", "Soups/Salads/Sandwiches"],
    "deli": ["Sandwiches", "Sandwiches/Salads/Mixed Buffet", "Soups/Salads/Sandwiches"],
    "salad": ["Salads", "Sandwiches/Salads/Mixed Buffet", "Soups/Salads/Sandwiches"],
    "juice": ["Juice, Smoothies, Fruit Salads"], "smoothie": ["Juice, Smoothies, Fruit Salads"],
    "indian": ["Indian", "Bangladeshi", "Pakistani"],
    "middle eastern": ["Middle Eastern", "Lebanese", "Turkish", "Iranian", "Egyptian"],
    "american": ["American", "New American"], "bbq": ["Barbecue"], "barbecue": ["Barbecue"],
    "latin": ["Latin American"], "kosher": ["Jewish/Kosher"], "halal": ["Middle Eastern"],
    "french": ["French", "New French"], "southern": ["Soul Food", "Creole", "Cajun", "Creole/Cajun"],
}
KNOWN_DOHMH_CUISINES = (
    "American", "Chinese", "Coffee/Tea", "Pizza", "Latin American", "Mexican", "Japanese", "Italian",
    "Bakery Products/Desserts", "Caribbean", "Chicken", "Donuts", "Juice, Smoothies, Fruit Salads",
    "Hamburgers", "Asian/Asian Fusion", "Sandwiches", "Spanish", "Korean", "Frozen Desserts", "Thai",
    "Jewish/Kosher", "Indian", "Tex-Mex", "Mediterranean", "French", "Middle Eastern",
    "Bagels/Pretzels", "Seafood", "New American", "Irish", "Sandwiches/Salads/Mixed Buffet", "Greek",
    "Eastern European", "Salads", "Southeast Asian", "Fusion", "Steakhouse", "Peruvian", "African",
    "Bangladeshi", "Turkish", "Vegan", "Soul Food", "Soups/Salads/Sandwiches", "Vegetarian",
    "Barbecue", "Continental", "Pancakes/Waffles", "Hawaiian", "Russian", "Australian",
    "Chinese/Japanese", "Tapas", "Brazilian", "Filipino", "Pakistani", "German", "Hotdogs/Pretzels",
    "Hotdogs", "New French", "Californian", "Creole", "Polish", "Ethiopian", "Chinese/Cuban",
    "Portuguese", "Soups", "Afghan", "Moroccan", "English", "Egyptian", "Scandinavian", "Armenian",
    "Nuts/Confectionary", "Cajun", "Indonesian", "Southwestern", "Basque", "Lebanese", "Creole/Cajun",
    "Iranian", "Czech", "Chilean", "Polynesian",
)
# Words that don't name a cuisine: "local coffee shop" -> "coffee", "italian restaurant" -> "italian".
# "store" is not here, so "american clothing store" never becomes a cuisine search.
_MEAL_WORDS = {"restaurant", "restaurants", "eatery", "eateries", "food", "lunch", "dinner"}
_FILLER_WORDS = _MEAL_WORDS | {
    "a", "an", "the", "some", "any", "local", "independent", "indie", "good", "great", "nice", "best", "cheap",
    "quick", "nearby", "cuisine", "shop", "shops", "place", "places", "spot", "spots", "joint", "joints",
    "house", "bar"}
# A plain "restaurant" means somewhere to have a meal, not a coffee or dessert counter.
_NOT_MEALS = {"Coffee/Tea", "Bakery Products/Desserts", "Donuts", "Frozen Desserts", "Nuts/Confectionary",
              "Juice, Smoothies, Fruit Salads"}
RESTAURANT_CUISINES = tuple(c for c in KNOWN_DOHMH_CUISINES if c not in _NOT_MEALS)
FOOD_WORDS = ("restaurant", "food", "eat", "lunch", "dinner", "breakfast", "brunch", "cafe", "coffee",
              "bar", "bakery", "dessert", "snack", "drink")
_GENERIC_NAME_WORDS = {"restaurant", "cafe", "bar", "kitchen", "nyc", "new", "york", "grill", "shop",
                       "eatery", "express", "food", "foods", "coffee", "pizza", "pizzeria", "deli"}


def _words(text):
    return (text or "").casefold().replace("\u00e9", "e").split()


def is_any_restaurant(text):
    """True for "restaurant" or "a good local restaurant": a meal, with no cuisine named."""
    words = set(_words(text))
    return bool(words & _MEAL_WORDS) and words <= _FILLER_WORDS


def dohmh_cuisines(cuisine):
    """DOHMH cuisine values for a user word or short phrase, or None when we cannot map it."""
    words = _words(cuisine)
    if not words:
        return None
    key = " ".join(words)
    if key in CUISINE_ALIASES:
        return list(CUISINE_ALIASES[key])
    if is_any_restaurant(key):
        return list(RESTAURANT_CUISINES)
    hits = [c for c in KNOWN_DOHMH_CUISINES if key in c.casefold()]
    if hits:
        return hits
    core = " ".join(w for w in words if w not in _FILLER_WORDS)
    for name in (core, core.removesuffix("s")):   # "cafes" -> "cafe"
        if name in CUISINE_ALIASES:
            return list(CUISINE_ALIASES[name])
    if not core:
        return None
    return [c for c in KNOWN_DOHMH_CUISINES if re.search(r"\b" + re.escape(core), c.casefold())] or None


def is_food_request(query=None, cuisine=None, category=None):
    """Only food businesses appear in DOHMH; bookstores and vintage shops do not."""
    if cuisine and dohmh_cuisines(cuisine):
        return True
    text = " ".join(filter(None, (query, cuisine, category))).casefold()
    return any(w in text for w in FOOD_WORDS) or dohmh_cuisines(text) is not None


def _soql_quote(text):
    return "'" + text.replace("'", "''") + "'"


def corridor_where(path, cuisines=None, half_width_m=CORRIDOR_HALF_WIDTH_M, spacing_m=CIRCLE_SPACING_M):
    """SoQL filter: circles along the route that together cover a corridor of half_width_m."""
    length = geo.path_length_m(path)
    spacing = max(spacing_m, length / (MAX_CIRCLES - 1)) if length else spacing_m
    radius = (half_width_m ** 2 + (spacing / 2) ** 2) ** 0.5
    circles = [f"within_circle(location, {lat:.6f}, {lng:.6f}, {radius:.0f})"
               for lat, lng in geo.sample_path(path, spacing)]
    where = "(" + " OR ".join(circles) + ")"
    if cuisines:
        where += " AND cuisine_description in (" + ", ".join(_soql_quote(c) for c in cuisines) + ")"
    return where


def _headers():
    token = os.environ.get("SOCRATA_APP_TOKEN")
    return {"X-App-Token": token} if token else {}


_cache, _cache_lock = {}, threading.Lock()


def query_rows(where, http=None, clock=time.monotonic):
    """Inspection rows for a SoQL filter. Live answers are kept for CACHE_SECONDS; failures are not kept."""
    params = {"$select": ",".join(COLUMNS), "$group": ",".join(COLUMNS), "$where": where,
              "$order": "camis, inspection_date DESC", "$limit": ROW_LIMIT}
    if http is not None:  # tests and callers with their own client
        return http.get_json(DATASET_URL, params, _headers())
    with _cache_lock:
        kept = _cache.get(where)
        if kept and clock() < kept[0]:
            return kept[1]
    rows = Http().get_json(DATASET_URL, params, _headers())
    with _cache_lock:
        for key in [k for k, (until, _) in _cache.items() if until <= clock()]:
            del _cache[key]
        _cache[where] = (clock() + CACHE_SECONDS, rows)
    return rows


def _day(value):
    return value[:10] if isinstance(value, str) and len(value) >= 10 else None


def display_name(dba):
    """'JOE'S PIZZA' -> "Joe's Pizza" (str.title would give "Joe'S")."""
    return " ".join(w[:1].upper() + w[1:].lower() for w in (dba or "").split())


def _address(row):
    street = " ".join((row.get("street") or "").split()).title()
    parts = [f"{row.get('building', '').strip()} {street}".strip(), row.get("boro"), row.get("zipcode")]
    return ", ".join(p for p in parts if p)


def parse_records(rows, fetched_at=None):
    """Collapse inspection rows into one record per CAMIS. Rows without coordinates are skipped."""
    by_camis = {}
    for row in rows:
        camis = row.get("camis")
        try:
            lat, lng = float(row.get("latitude")), float(row.get("longitude"))
        except (TypeError, ValueError):
            continue
        if not camis or lat == 0 or lng == 0:
            continue
        rec = by_camis.setdefault(camis, {
            "camis": camis, "name": display_name(row.get("dba")), "lat": lat, "lng": lng,
            "cuisine": row.get("cuisine_description"), "address": _address(row),
            "inspection_grade": None, "inspection_date": None, "last_inspection_date": None,
            "source": SOURCE_LABEL, "fetched_at": fetched_at,
        })
        day = _day(row.get("inspection_date"))
        if day and day != NOT_INSPECTED_DATE:
            if rec["last_inspection_date"] is None or day > rec["last_inspection_date"]:
                rec["last_inspection_date"] = day
        grade = row.get("grade")
        if grade in LETTER_GRADES and day and day != NOT_INSPECTED_DATE:
            graded_on = _day(row.get("grade_date")) or day
            if rec["inspection_date"] is None or graded_on > rec["inspection_date"]:
                rec["inspection_grade"], rec["inspection_date"] = grade, graded_on
    for rec in by_camis.values():
        if rec["inspection_grade"]:
            rec["inspection_status"] = "graded"
        elif rec["last_inspection_date"]:
            rec["inspection_status"] = "no_letter_grade"
        else:
            rec["inspection_status"] = "not_yet_inspected"
    return list(by_camis.values())


def within_corridor(records, path, half_width_m=CORRIDOR_HALF_WIDTH_M):
    """The SoQL circles overlap a little past the corridor; trim to the true distance."""
    return [r for r in records if geo.distance_to_path_m((r["lat"], r["lng"]), path) <= half_width_m]


def fetch_corridor(path, cuisine=None, http=None, fetched_at=None, half_width_m=CORRIDOR_HALF_WIDTH_M):
    """DOHMH records along a route, deduplicated, optionally filtered by cuisine."""
    rows = query_rows(corridor_where(path, dohmh_cuisines(cuisine), half_width_m), http)
    return within_corridor(parse_records(rows, fetched_at), path, half_width_m)


MAX_NEAR_POINTS = 20


def fetch_near(points, http=None, fetched_at=None, radius_m=MATCH_RADIUS_M):
    """Records within radius_m of specific places, any cuisine, in one query. Used before saying
    "no_record" about a Google place: the corridor search alone can miss a restaurant that sits
    just off the corridor or is filed under another cuisine."""
    pts = list(points)[:MAX_NEAR_POINTS]
    if not pts:
        return []
    where = " OR ".join(f"within_circle(location, {lat:.6f}, {lng:.6f}, {radius_m})" for lat, lng in pts)
    return parse_records(query_rows(where, http), fetched_at)


def name_tokens(name):
    words = set(chains.normalize_name(name).split())
    specific = words - _GENERIC_NAME_WORDS
    return specific or words


def name_similarity(a, b):
    """Shared specific words over the shorter name's word count. Shared numbers alone never count:
    ":3 COFFEE" is not "Thai Mis Delicias (truck.3)"."""
    ta, tb = name_tokens(a), name_tokens(b)
    if not ta or not tb:
        return 0.0
    if ta == tb:
        return 1.0
    shared = ta & tb
    if all(word.isdigit() for word in shared):
        return 0.0
    return len(shared) / min(len(ta), len(tb))


def match_record(name, lat, lng, records, radius_m=MATCH_RADIUS_M, min_similarity=0.5):
    """The DOHMH record for a business seen elsewhere (e.g. Google Places), or None.
    Needs both a similar name and a nearby location, so two "Joe's Pizza" never mix."""
    best = None
    for rec in records:
        dist = geo.haversine_m((lat, lng), (rec["lat"], rec["lng"]))
        if dist > radius_m:
            continue
        sim = name_similarity(name, rec["name"])
        if sim >= min_similarity and (best is None or (sim, -dist) > best[0]):
            best = ((sim, -dist), rec)
    return best[1] if best else None


def lookup(name, lat=None, lng=None, http=None, fetched_at=None):
    """Find one business's record by name (and location when known). Returns a dict that always
    says whether municipal data is available, and why not when it is not."""
    if lat is not None and lng is not None:
        if not geo.in_nyc((lat, lng)):
            return {"municipal_data_available": False, "inspection_status": "not_applicable",
                    "reason": "outside New York City"}
        where = f"within_circle(location, {lat:.6f}, {lng:.6f}, {MATCH_RADIUS_M})"
        rec = match_record(name, lat, lng, parse_records(query_rows(where, http), fetched_at))
        candidates = [rec] if rec else []
    else:
        # DBA names are stored upper-case. An exact match is fast; LIKE or upper() scans the whole
        # dataset and Socrata times out (503), so without a location we only match exact names.
        exact = " ".join(name.upper().split())
        if not exact:
            return {"municipal_data_available": False, "inspection_status": "no_record",
                    "reason": "no name given"}
        candidates = parse_records(query_rows(f"dba = {_soql_quote(exact)}", http), fetched_at)
    if not candidates:
        return {"municipal_data_available": False, "inspection_status": "no_record",
                "reason": "no matching DOHMH record found; this is not proof the business has none"}
    if len(candidates) > 1:
        return {"municipal_data_available": False, "inspection_status": "no_record",
                "reason": f"{len(candidates)} DOHMH records share this name; give a location"}
    rec = candidates[0]
    return {**{k: rec[k] for k in ("name", "address", "cuisine", "inspection_grade", "inspection_date",
                                   "last_inspection_date", "inspection_status", "source", "fetched_at")},
            "municipal_data_available": True}
