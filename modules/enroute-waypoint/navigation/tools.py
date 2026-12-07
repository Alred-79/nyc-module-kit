"""Agent-facing navigation tools with the same names and arguments as backend/mock_tools.py.

One NavigationTools per trip. The backend passes get_endpoints, which returns the trip's
((origin_lat, origin_lng), (dest_lat, dest_lng)) or None, so find_places always searches the
real active route. Wiring (backend/agent.py, Person 1):

    nav = NavigationTools(lambda: endpoints_of(trip))
    tools = nav.agent_tools()                # get_route, find_places, get_municipal_data
    # Discover (Person 3): find_candidates = nav.discovery_candidates
    # Confirm step: new_route = nav.route_with_stops([(lat, lng), ...])
"""
import logging

from . import detour, geo, municipal, search
from .http import HttpError
from .routing import RoutingError

log = logging.getLogger(__name__)
DISCOVER_LIMIT = 5
_GRADES = ("A", "B", "C")


def _key(*points):
    return tuple((round(p[0], 5), round(p[1], 5)) for p in points)


class NavigationTools:
    def __init__(self, get_endpoints, services=None, mode=None, get_position=None):
        self.get_endpoints = get_endpoints
        self.get_position = get_position or (lambda: None)
        self._services, self._mode = services, mode
        self._routes = {}          # in-memory only, cleared with the trip
        self.last_error = None
        self.last_notes = []

    # -- internals --------------------------------------------------------------------------
    def _mode_for(self, origin, destination):
        return self._mode or search.choose_mode(origin, destination)

    def _services_for(self, mode):
        if self._services is None:
            self._services = search.services_for(mode)
        return self._services

    def _route(self, origin, destination, stops=()):
        key = _key(origin, destination, *stops)
        if key not in self._routes:
            mode = self._mode_for(origin, destination)
            self._routes[key] = {**self._services_for(mode).route(origin, destination, stops), "mode": mode}
        return self._routes[key]

    def _fail(self, err):
        self.last_error = str(err)
        log.warning("navigation tool failed: %s", err)

    # -- agent tools ------------------------------------------------------------------------
    def get_route(self, origin_lat: float, origin_lng: float, dest_lat: float, dest_lng: float) -> dict:
        """Walking route from origin to destination: duration_seconds, distance_meters and the
        verified step-by-step directions. Use these steps; never write directions yourself."""
        try:
            r = self._route((origin_lat, origin_lng), (dest_lat, dest_lng))
        except (HttpError, RoutingError) as err:
            self._fail(err)
            return {"error": "walking route unavailable", "source": "none"}
        return {k: r[k] for k in ("duration_seconds", "distance_meters", "steps", "source", "mode")}

    def find_places(self, query: str, cuisine: str = None, max_detour_seconds: int = 300,
                    exclude_chains: bool = True, min_inspection_grade: str = None) -> list:
        """Businesses along the active walking route that match the request, with the real
        extra walking time (detour_seconds). Returns at most three options within
        max_detour_seconds, independent businesses first. min_inspection_grade ("A", "B" or
        "C") keeps only NYC restaurants whose latest DOHMH letter grade is at least that.
        is_known_chain=false means "not on our chain list", not "verified independent".
        inspection_date is when the grade was given, not a guarantee of current conditions.
        Returns [] when no trip route is set or nothing qualifies."""
        return self._search([{"query": query, "cuisine": cuisine}], max_detour_seconds, exclude_chains,
                            min_inspection_grade, detour.MAX_RESULTS)

    def get_municipal_data(self, place_name: str, lat: float = None, lng: float = None) -> dict:
        """NYC DOHMH inspection record (letter grade and inspection date) for one business.
        Give lat/lng when known; a name alone matches exact names only. municipal_data_available
        false means no record was found, which is not proof the business has none."""
        try:
            return municipal.lookup(place_name, lat, lng, fetched_at=search._today())
        except HttpError as err:
            self._fail(err)
            return {"municipal_data_available": False, "inspection_status": "unavailable",
                    "reason": "NYC inspection data could not be reached"}

    def agent_tools(self):
        return [self.get_route, self.find_places, self.get_municipal_data]

    # -- for Discover and the confirm step (not given to the model) ---------------------------
    def discovery_candidates(self, categories, max_detour_seconds=detour.DEFAULT_MAX_DETOUR_SECONDS):
        """Person 3's find_candidates(categories): up to five places on the route still ahead,
        each with a `category`, detours measured from the current position."""
        searches = [{"query": c, "category": c} for c in categories if isinstance(c, str) and c.strip()]
        return self._search(searches, max_detour_seconds, True, None, DISCOVER_LIMIT, from_position=True)

    def route_with_stops(self, stops):
        """Re-route through confirmed stops (in walking order) to the unchanged destination."""
        ends = self.get_endpoints()
        if ends is None:
            raise RoutingError("trip has no route")
        origin, destination = ends
        base = self._route(origin, destination)
        path = geo.decode_polyline(base["polyline"]) if base.get("polyline") else [origin, destination]
        ordered = sorted(stops, key=lambda s: geo.progress_along_path_m(s, path))
        return self._route(origin, destination, ordered)

    # -- shared search ------------------------------------------------------------------------
    def _search(self, searches, max_detour_seconds, exclude_chains, min_grade, limit, from_position=False):
        self.last_error, self.last_notes = None, []
        ends = self.get_endpoints()
        if ends is None or not searches:
            return []
        origin, destination = ends
        max_detour = max(1, min(int(max_detour_seconds or detour.DEFAULT_MAX_DETOUR_SECONDS), 1800))
        min_grade = (min_grade or "").strip().upper() or None
        if min_grade not in _GRADES:
            min_grade = None
        try:
            route = self._route(origin, destination)
            mode = route["mode"]
            start = origin
            current = self.get_position() if from_position else None
            if current is not None:
                path = geo.decode_polyline(route["polyline"]) if route.get("polyline") else [origin, destination]
                rest = geo.remaining_path(path, current)
                start = tuple(current)
                route = {**route, "polyline": geo.encode_polyline([start, *rest[1:]] or [start, destination])}
            result = search.find_along_route(
                start, destination, searches, services=self._services_for(mode), mode=mode, route=route,
                max_detour_seconds=max_detour, exclude_chains=exclude_chains,
                min_inspection_grade=min_grade, limit=limit)
        except (HttpError, RoutingError) as err:
            self._fail(err)
            return []
        self.last_notes = result["notes"]
        return result["candidates"]
