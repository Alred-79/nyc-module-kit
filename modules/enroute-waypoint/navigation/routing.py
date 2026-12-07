"""Google Routes API: walking directions and the walking times used for detours.

Only verified routing data leaves this module: we never write directions ourselves.
Key: GOOGLE_MAPS_API_KEY (needs Routes API enabled). Route results are kept in memory only.
"""
import os

from .http import Http

ROUTES_URL = "https://routes.googleapis.com/directions/v2:computeRoutes"
MATRIX_URL = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
SOURCE = "google-routes"
ROUTE_FIELDS = ",".join((
    "routes.duration", "routes.distanceMeters", "routes.polyline.encodedPolyline",
    "routes.legs.steps.navigationInstruction.instructions", "routes.legs.steps.distanceMeters",
    "routes.legs.steps.startLocation", "routes.legs.steps.endLocation",
))
MATRIX_FIELDS = "originIndex,destinationIndex,status,condition,duration,distanceMeters"
MAX_INTERMEDIATES = 25


class RoutingError(RuntimeError):
    pass


def api_key():
    key = os.environ.get("GOOGLE_MAPS_API_KEY")
    if not key:
        raise RoutingError("GOOGLE_MAPS_API_KEY is not set")
    return key


def _latlng(point):
    return {"latitude": point[0], "longitude": point[1]}


def _waypoint(point):
    return {"location": {"latLng": _latlng(point)}}


def _point(location):
    ll = (location or {}).get("latLng") or {}
    return {"lat": ll.get("latitude"), "lng": ll.get("longitude")}


def parse_duration(value):
    """Routes API durations are strings like "165s" or "3.5s"; returns whole seconds."""
    if value is None:
        return None
    return int(round(float(str(value).rstrip("s"))))


def route_request(origin, destination, stops=()):
    if len(stops) > MAX_INTERMEDIATES:
        raise RoutingError(f"at most {MAX_INTERMEDIATES} stops")
    body = {"origin": _waypoint(origin), "destination": _waypoint(destination),
            "travelMode": "WALK", "languageCode": "en-US", "units": "METRIC"}
    if stops:
        body["intermediates"] = [_waypoint(s) for s in stops]
    return body


def parse_route(response, origin, destination, stops=()):
    routes = (response or {}).get("routes") or []
    if not routes:
        raise RoutingError("no walking route found")
    r = routes[0]
    details = []
    for leg in r.get("legs") or []:
        for step in leg.get("steps") or []:
            text = " ".join(((step.get("navigationInstruction") or {}).get("instructions") or "").split())
            if text:
                details.append({"instruction": text, "distance_meters": step.get("distanceMeters"),
                                "start": _point(step.get("startLocation")), "end": _point(step.get("endLocation"))})
    return {
        "origin": {"lat": origin[0], "lng": origin[1]},
        "destination": {"lat": destination[0], "lng": destination[1]},
        "stops": [{"lat": s[0], "lng": s[1]} for s in stops],
        "duration_seconds": parse_duration(r.get("duration")),
        "distance_meters": r.get("distanceMeters"),
        "polyline": (r.get("polyline") or {}).get("encodedPolyline"),
        "steps": [d["instruction"] for d in details],
        "step_details": details,
        "source": SOURCE,
    }


def compute_route(origin, destination, stops=(), http=None, key=None):
    """Walking route, optionally through stops in the given order. The destination never changes."""
    headers = {"X-Goog-Api-Key": key or api_key(), "X-Goog-FieldMask": ROUTE_FIELDS}
    resp = (http or Http()).post_json(ROUTES_URL, route_request(origin, destination, stops), headers)
    return parse_route(resp, origin, destination, stops)


def _matrix(origins, destinations, http, key):
    body = {"origins": [{"waypoint": _waypoint(p)} for p in origins],
            "destinations": [{"waypoint": _waypoint(p)} for p in destinations],
            "travelMode": "WALK"}
    headers = {"X-Goog-Api-Key": key, "X-Goog-FieldMask": MATRIX_FIELDS}
    elements = http.post_json(MATRIX_URL, body, headers)
    out = {}
    for el in elements or []:
        status = el.get("status") or {}
        if status.get("code") or el.get("condition") != "ROUTE_EXISTS":
            continue  # no walking route; caller drops the candidate
        out[(el.get("originIndex", 0), el.get("destinationIndex", 0))] = parse_duration(el.get("duration"))
    return out


def walking_legs(origin, destination, stops, http=None, key=None):
    """Walking seconds for origin->destination and, per stop, (origin->stop, stop->destination).

    Two small matrix calls (1 x (n+1) and n x 1 = 2n+1 billed elements) instead of one
    (n+1) x (n+1) call. Returns (direct_seconds or None, [(a, b) or (None, None), ...])."""
    http, key = http or Http(), key or api_key()
    if not stops:
        first = _matrix([origin], [destination], http, key)
        return first.get((0, 0)), []
    first = _matrix([origin], [*stops, destination], http, key)
    second = _matrix(list(stops), [destination], http, key)
    direct = first.get((0, len(stops)))
    legs = [(first.get((0, i)), second.get((i, 0))) for i in range(len(stops))]
    return direct, legs
