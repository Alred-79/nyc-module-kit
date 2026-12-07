"""Walking routes from OpenStreetMap data through an OSRM server. No key.

Used when GOOGLE_MAPS_API_KEY is unset. The default server is FOSSGIS's public one, which is a shared
free service: one call per new route or stop change, a short timeout, no retries. Run your own OSRM and
set OSRM_BASE_URL before real people use the app. The server receives the start, stops and destination.
Data: (c) OpenStreetMap contributors, ODbL.
"""
import os

from . import geo
from .http import Http
from .routing import RoutingError

DEFAULT_BASE_URL = "https://routing.openstreetmap.de/routed-foot"
SOURCE = "openstreetmap"
HEADERS = {"User-Agent": "nyc-waypoint-student-project/0.2"}  # generic on purpose: no names or emails
PARAMS = {"steps": "true", "overview": "full", "geometries": "geojson"}
TIMEOUT_SECONDS = 5
MAX_SNAP_M = 250       # farther than this from any path means the server doesn't cover the place
MAX_NAME_CHARS = 80
COMPASS = ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")
TURNS = {"left": "left", "right": "right", "slight left": "slightly left", "slight right": "slightly right",
         "sharp left": "sharp left", "sharp right": "sharp right"}


def _name(step):
    """Street name, or "" when the path has none. Anyone can edit OSM, so keep it short and printable."""
    name = " ".join((step.get("name") or "").split())
    return name if name.isprintable() and len(name) <= MAX_NAME_CHARS else ""


def instruction(step, next_name="", last_leg=True):
    """Plain words for one OSRM step. "the path" when it has no name, so See never matches it to a sign."""
    move, name = step["maneuver"], _name(step)
    if move["type"] == "arrive":
        return "Arrive: your destination" if last_leg else "Arrive: your stop"
    if move["type"] == "depart":
        heading = "Head " + COMPASS[round(move.get("bearing_after", 0) / 45) % 8]
        return f"{heading} on {name}" if name else heading + (f" toward {next_name}" if next_name else "")
    if move.get("modifier") == "uturn":
        return f"Turn around on {name or 'the path'}"
    turn = TURNS.get(move.get("modifier"))
    return f"Turn {turn} onto {name or 'the path'}" if turn and move["type"] != "new name" \
        else f"Continue on {name or 'the path'}"


def _point(lng_lat):
    return {"lat": lng_lat[1], "lng": lng_lat[0]}


def _leg_steps(steps, last_leg):
    """Steps of one leg. A run of short unnamed pieces (a park, a plaza) becomes one step."""
    out, i = [], 0
    while i < len(steps):
        j = i + 1
        unnamed = not _name(steps[i]) and steps[i]["maneuver"]["type"] not in ("depart", "arrive")
        while unnamed and not _name(steps[j]) and steps[j]["maneuver"]["type"] != "arrive":
            j += 1
        text = "Follow the path on the map" if j - i > 1 else instruction(
            steps[i], _name(steps[i + 1]) if i + 1 < len(steps) else "", last_leg)
        end = steps[min(j, len(steps) - 1)]
        out.append({"instruction": text, "distance_meters": round(sum(s["distance"] for s in steps[i:j])),
                    "start": _point(steps[i]["maneuver"]["location"]), "end": _point(end["maneuver"]["location"])})
        i = j
    return out


def parse_route(response, origin, destination, stops=()):
    """OSRM's answer in the same shape as routing.parse_route. Raises RoutingError."""
    try:
        if response["code"] != "Ok":
            raise RoutingError("no walking route found")
        if any(w["distance"] > MAX_SNAP_M for w in response["waypoints"]):
            raise RoutingError("no mapped path near one of the points")
        r = response["routes"][0]
        path = [(lat, lng) for lng, lat in r["geometry"]["coordinates"]]
        details = [d for i, leg in enumerate(r["legs"]) for d in _leg_steps(leg["steps"], i == len(r["legs"]) - 1)]
        duration, distance = round(r["duration"]), round(r["distance"])
    except (KeyError, IndexError, TypeError, ValueError) as problem:
        raise RoutingError(f"unexpected OSRM answer ({type(problem).__name__})") from None
    if len(path) < 2 or not details:
        raise RoutingError("no walking route found")
    return {
        "origin": {"lat": origin[0], "lng": origin[1]},
        "destination": {"lat": destination[0], "lng": destination[1]},
        "stops": [{"lat": s[0], "lng": s[1]} for s in stops],
        "duration_seconds": duration,
        "distance_meters": distance,
        "polyline": geo.encode_polyline(path),
        "steps": [d["instruction"] for d in details],
        "step_details": details,
        "source": SOURCE,
    }


def compute_route(origin, destination, stops=(), http=None, base_url=None):
    """Walking route through stops in the given order. Raises RoutingError, HttpError or OSError."""
    base = (base_url or os.environ.get("OSRM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    points = ";".join(f"{lng:.6f},{lat:.6f}" for lat, lng in (origin, *stops, destination))
    http = http or Http(timeout=TIMEOUT_SECONDS, retry=False)
    return parse_route(http.get_json(f"{base}/route/v1/foot/{points}", PARAMS, HEADERS), origin, destination, stops)
