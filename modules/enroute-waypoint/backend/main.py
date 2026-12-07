"""Local FastAPI server for NYC Waypoint.

Run from modules/enroute-waypoint:  uvicorn backend.main:app --reload --port 8000
Endpoints are described in docs/api-contracts.md.
"""
import base64
import logging
import os
import threading
from dataclasses import asdict

from navigation.http import HttpError
from navigation.routing import RoutingError

from . import agent as waypoint_agent
from . import sandbox
from .schemas import (ChatRequest, ChatResponse, ConfirmRequest, DiscoverRequest, DiscoverResponse, Preferences,
                      RemoveStopRequest, SeeRequest, TripRequest, location_errors, preference_errors)
from .state import TripStore
from .trip_tools import TripTools, candidate_from_place

log = logging.getLogger(__name__)
store = TripStore()
MAX_PHOTO_BYTES = 5_000_000
USE_TOOLS = "\n[Call the elevator or trip tool for this message before you answer. Earlier answers are not enough.]"
DISCOVER_WAIT_SECONDS = 1  # a GPS update never queues behind a long chat turn

_locks_guard = threading.Lock()
_trip_locks = {}


def trip_lock(trip_id):
    """One lock per trip: chat turns, GPS updates and route changes for a trip run one at a time."""
    with _locks_guard:
        return _trip_locks.setdefault(trip_id, threading.Lock())


def route_context(trip):
    """The current route and confirmed stops, so the agent answers about the real route."""
    if trip.route is None:
        return {"route": None}
    r = trip.route
    return {"route": {
        "origin": asdict(r.origin),
        "destination": asdict(r.destination),
        "duration_seconds": r.duration_seconds,
        "confirmed_stops": [{"place_id": s.place_id, "name": s.name, "detour_seconds": s.detour_seconds}
                            for s in r.stops],
    }}


def unique_candidates(found):
    """Distinct businesses from the searches of one turn, in the order found."""
    return list({p["place_id"]: candidate_from_place(p) for p in reversed(found)}.values())[::-1]


def decode_photo(data_url):
    """Image bytes from a data URL (or plain base64). Raises ValueError."""
    encoded = data_url.split(",", 1)[1] if data_url.startswith("data:") and "," in data_url else data_url
    if len(encoded) > MAX_PHOTO_BYTES * 4 // 3 + 4:
        raise ValueError("photo is too large; shrink it to 1024 px first")
    try:
        data = base64.b64decode(encoded, validate=True)
    except ValueError:
        data = b""
    if not data:
        raise ValueError("photo must be a base64 image data URL")
    return data


def build_router(watch=None):
    """Every endpoint. create_app serves it at the root; service.py gives it to the owner's host."""
    from fastapi import APIRouter, HTTPException

    from .elevator_api import add_routes

    # intelligence/vision.py reads this too; its own default (400) is too small for models that think first.
    os.environ.setdefault("BEDROCK_MAX_TOKENS", str(waypoint_agent.DEFAULT_MAX_TOKENS))
    router = APIRouter()
    add_routes(router, read_photo=lambda photo: read_photo(photo), watch=watch)
    trip_tools, agents = {}, {}  # by trip_id

    def tools_for(trip):
        return trip_tools.setdefault(trip.trip_id, TripTools(trip, store, watch=watch))

    def get_trip_or_404(trip_id):
        trip = store.get(trip_id)
        if trip is None:
            raise HTTPException(404, "unknown trip")
        return trip

    def check(errors):
        if errors:
            raise HTTPException(422, errors)

    def set_preferences(trip, prefs):
        if prefs:
            prefs = Preferences(**prefs) if isinstance(prefs, dict) else prefs
            check(preference_errors(prefs))
            trip.preferences = prefs

    def require_bedrock():
        if waypoint_agent.missing_env():
            raise HTTPException(503, "Bedrock is not configured; set " + ", ".join(waypoint_agent.missing_env()))

    def routed(action):
        """Run a step that calls the routing service; report an outage instead of crashing."""
        try:
            return action()
        except (HttpError, RoutingError) as problem:
            log.warning("routing failed: %s", problem)
            raise HTTPException(502, "walking route unavailable; try again")

    def read_photo(data_url):
        try:
            return decode_photo(data_url)
        except ValueError as problem:
            raise HTTPException(422, str(problem))

    @router.get("/health")
    def health():
        return {"ok": True, "bedrock_configured": not waypoint_agent.missing_env(),
                "sandbox_configured": sandbox.available()}

    @router.post("/trips")
    def create_trip(req: TripRequest):
        check(location_errors(req.origin, req.destination))
        trip = store.get_or_create()
        set_preferences(trip, req.preferences)
        routed(lambda: tools_for(trip).plan(req.origin, req.destination))
        return {"trip_id": trip.trip_id, "route": asdict(trip.route)}

    @router.post("/chat")
    def chat(req: ChatRequest) -> ChatResponse:
        check(location_errors(req.origin, req.destination, req.location))
        photo = read_photo(req.photo) if req.photo else None
        trip = store.get_or_create(req.trip_id)
        with trip_lock(trip.trip_id):
            set_preferences(trip, req.preferences)
            require_bedrock()
            tools = tools_for(trip)
            if req.origin and req.destination and trip.route is None:
                routed(lambda: tools.plan(req.origin, req.destination))
            if req.location:
                trip.position = req.location
            if trip.trip_id not in agents:
                agents[trip.trip_id] = waypoint_agent.build_agent(extra_tools=tools.agent_tools())
            tools.found.clear()
            tools.transit.clear()
            tools.photo = (photo, req.step_index) if photo else None
            context = (f"[New York time: {tools.watch.clock().isoformat(timespec='minutes')}]\n"
                       f"[trip preferences: {asdict(trip.preferences)}]\n"
                       f"[current trip: {route_context(trip)}]\n"
                       + ("[a photo is attached to this message]\n" if photo else "") + req.message)
            store.add_message(trip, "user", context)
            before = set(trip.pending)
            try:
                reply = waypoint_agent.run_turn(agents[trip.trip_id], trip.history)
                if tools.needs_lookup(reply):  # try once more; check_reply removes the claim if this fails too
                    reply = waypoint_agent.run_turn(agents[trip.trip_id], [
                        *trip.history[:-1], {"role": "user", "content": context + USE_TOOLS}])
            except Exception as problem:  # boto3 errors; boto3 is not imported here
                trip.history.pop()  # an unanswered message would confuse the next turn
                log.warning("chat turn failed: %s", type(problem).__name__, exc_info=True)
                busy = type(problem).__name__ == "ThrottlingException"
                raise HTTPException(429 if busy else 502, "the assistant is busy; wait a moment and try again" if busy
                                    else "the assistant is unavailable; try again")
            finally:
                tools.photo = None
            new = [trip.pending[k] for k in trip.pending if k not in before]
            waiting = new or list(trip.pending.values())
            reply = tools.check_reply(reply, pending=waiting[-1].candidate.name if waiting else None)
            store.add_message(trip, "assistant", reply)
            return ChatResponse(trip_id=trip.trip_id, reply=reply, candidates=unique_candidates(tools.found),
                                pending=new[-1] if new else None)

    @router.post("/see")
    def see(req: SeeRequest):
        trip = get_trip_or_404(req.trip_id)
        check(location_errors(req.location))
        photo = read_photo(req.photo)
        require_bedrock()
        if req.location:
            trip.position = req.location
        try:
            result = tools_for(trip).check_photo(photo, req.step_index)
        except IndexError:
            raise HTTPException(422, "the route has no such step")
        except Exception as problem:  # boto3 errors; boto3 is not imported here
            log.warning("photo check failed: %s", type(problem).__name__)
            raise HTTPException(502, "photo check unavailable; follow the map")
        return {**result, "step_index": req.step_index}

    @router.post("/discover")
    def discover(req: DiscoverRequest) -> DiscoverResponse:
        """The GPS handler: send every location update here. It never calls a model."""
        trip = get_trip_or_404(req.trip_id)
        check(location_errors(req.location))
        lock = trip_lock(trip.trip_id)
        if not lock.acquire(timeout=DISCOVER_WAIT_SECONDS):
            return DiscoverResponse(reason="busy")
        try:
            set_preferences(trip, req.preferences)
            suggestions, reason = tools_for(trip).gps_update(req.location)
            return DiscoverResponse(suggestions=suggestions, reason=reason)
        finally:
            lock.release()

    @router.post("/trips/{trip_id}/confirm")
    def confirm(trip_id: str, req: ConfirmRequest):
        trip = get_trip_or_404(trip_id)
        with trip_lock(trip_id):
            try:
                return asdict(routed(lambda: store.confirm(trip, req.proposal_id, req.accept,
                                                           reroute=tools_for(trip).route_through)))
            except KeyError:
                raise HTTPException(404, "unknown or already answered proposal")
            except ValueError as problem:
                raise HTTPException(409, str(problem))

    @router.post("/trips/{trip_id}/remove-stop")
    def remove_stop(trip_id: str, req: RemoveStopRequest):
        trip = get_trip_or_404(trip_id)
        with trip_lock(trip_id):
            try:
                return asdict(routed(lambda: store.remove_stop(trip, req.place_id,
                                                               reroute=tools_for(trip).route_through)))
            except KeyError:
                raise HTTPException(404, "that stop is not on the route")

    @router.get("/trips/{trip_id}")
    def get_trip(trip_id: str):
        trip = get_trip_or_404(trip_id)
        return {"trip_id": trip.trip_id, "preferences": asdict(trip.preferences),
                "route": asdict(trip.route) if trip.route else None,
                "pending": [asdict(p) for p in trip.pending.values()]}

    return router


def create_app():
    from fastapi import FastAPI

    app = FastAPI(title="NYC Waypoint", version="0.3.0")
    app.include_router(build_router())
    return app


try:
    app = create_app()
except ImportError:  # FastAPI not installed (e.g. repository checks)
    app = None
