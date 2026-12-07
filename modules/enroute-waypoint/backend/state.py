"""In-memory trip state: conversation context, preferences, route and pending confirmations.

Nothing is persisted; restarting the server clears every trip (by design: no location history kept).
"""
import threading
import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from .schemas import Candidate, LatLng, Preferences, Proposal, Route

MAX_HISTORY = 12  # messages kept per trip, to bound tokens sent to the model


@dataclass
class Trip:
    trip_id: str
    preferences: Preferences = field(default_factory=Preferences)
    route: Optional[Route] = None
    history: List[dict] = field(default_factory=list)
    pending: Dict[str, Proposal] = field(default_factory=dict)
    position: Optional[LatLng] = None       # last GPS fix only, no history
    known_places: Dict[str, Candidate] = field(default_factory=dict)  # places shown on this trip


class TripStore:
    def __init__(self):
        self._trips: Dict[str, Trip] = {}
        self._lock = threading.Lock()

    def get_or_create(self, trip_id: Optional[str] = None) -> Trip:
        with self._lock:
            if trip_id and trip_id in self._trips:
                return self._trips[trip_id]
            trip = Trip(trip_id=trip_id or uuid.uuid4().hex[:12])
            self._trips[trip.trip_id] = trip
            return trip

    def get(self, trip_id: str) -> Optional[Trip]:
        return self._trips.get(trip_id)

    def add_message(self, trip: Trip, role: str, content: str) -> None:
        trip.history.append({"role": role, "content": content})
        del trip.history[:-MAX_HISTORY]
        while trip.history and trip.history[0]["role"] != "user":
            del trip.history[0]  # Bedrock refuses a conversation that starts with the assistant

    def propose_stop(self, trip: Trip, candidate: Candidate) -> Proposal:
        """Record a stop the agent suggests. The route does not change until confirm()."""
        proposal = Proposal(proposal_id=uuid.uuid4().hex[:8], candidate=candidate)
        trip.pending[proposal.proposal_id] = proposal
        return proposal

    def confirm(self, trip: Trip, proposal_id: str, accept: bool, reroute=None) -> Route:
        """Deterministic confirmation step: only here can the route change.

        Raises KeyError for an unknown proposal and ValueError if the stop cannot be applied.
        A refused proposal stays pending, so the user can fix the cause (e.g. raise the detour
        limit) and retry, or decline it. The original destination is always preserved.
        reroute(stops) returns the new Route through all stops; if it raises, nothing changes.
        """
        proposal = trip.pending.get(proposal_id)
        if proposal is None:
            raise KeyError(proposal_id)
        if trip.route is None:
            raise ValueError("trip has no route yet")
        if accept:
            if proposal.candidate.detour_seconds is not None and \
                    proposal.candidate.detour_seconds > trip.preferences.max_detour_seconds:
                raise ValueError("stop exceeds the trip's maximum detour")
            if all(s.place_id != proposal.candidate.place_id for s in trip.route.stops):
                self._set_stops(trip, [*trip.route.stops, proposal.candidate], reroute)
        del trip.pending[proposal_id]
        return trip.route

    def remove_stop(self, trip: Trip, place_id: str, reroute=None) -> Route:
        """Take a confirmed stop off the route. Raises KeyError if it isn't on it."""
        stops = [s for s in (trip.route.stops if trip.route else []) if s.place_id != place_id]
        if trip.route is None or len(stops) == len(trip.route.stops):
            raise KeyError(place_id)
        self._set_stops(trip, stops, reroute)
        return trip.route

    @staticmethod
    def _set_stops(trip, stops, reroute):
        if reroute is None:
            trip.route.stops = stops
        else:
            trip.route = reroute(stops)
