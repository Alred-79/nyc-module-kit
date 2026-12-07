"""Decide when an opted-in pedestrian can be checked for suggestions."""

import math


LATITUDE = "lat"
LONGITUDE = "lng"
NAVIGATION_ACTIVE = "navigation_active"
LAST_CHECK_POSITION = "last_check_position"
LAST_SUGGESTION_TIME = "last_suggestion_time"
MOVEMENT_METERS = "movement_meters"
COOLDOWN_SECONDS = "cooldown_seconds"

# Initial movement and cooldown thresholds from the project spec.
DEFAULT_MOVEMENT_METERS = 200
DEFAULT_COOLDOWN_SECONDS = 120
EARTH_RADIUS_METERS = 6_371_000
NOT_OPTED_IN = "not_opted_in"
NAVIGATION_INACTIVE = "navigation_inactive"
INVALID_GPS = "invalid_gps"
BASELINE_REQUIRED = "baseline_required"
INSUFFICIENT_MOVEMENT = "insufficient_movement"
COOLDOWN_ACTIVE = "cooldown_active"


def haversine_meters(lat1, lon1, lat2, lon2):
    """Return the great-circle distance between two coordinates in degrees."""
    lat1, lon1, lat2, lon2 = map(math.radians, (lat1, lon1, lat2, lon2))
    a = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_METERS * math.asin(math.sqrt(min(1, max(0, a))))


def _coordinates(position):
    if not isinstance(position, dict):
        return None
    lat, lon = position.get(LATITUDE), position.get(LONGITUDE)
    if type(lat) not in (int, float) or type(lon) not in (int, float):
        return None
    if -90 <= lat <= 90 and -180 <= lon <= 180:
        return lat, lon
    return None


def should_check_for_suggestions(state, current_position, now, opted_in, settings=None):
    """Evaluate eligibility using the last recorded check and suggestion."""
    return suggestion_gate_reason(state, current_position, now, opted_in, settings) is None


def suggestion_gate_reason(state, current_position, now, opted_in, settings=None, *, user_requested=False):
    """Return the first blocking gate, or None when the check can run."""
    if not opted_in:
        return NOT_OPTED_IN
    if not state.get(NAVIGATION_ACTIVE):
        return NAVIGATION_INACTIVE
    current = _coordinates(current_position)
    if current is None:
        return INVALID_GPS
    if user_requested:
        return None
    previous = _coordinates(state.get(LAST_CHECK_POSITION))
    if previous is None:
        return BASELINE_REQUIRED

    settings = settings if settings is not None else {}
    minimum_distance = settings.get(MOVEMENT_METERS, DEFAULT_MOVEMENT_METERS)
    if haversine_meters(*previous, *current) < minimum_distance:
        return INSUFFICIENT_MOVEMENT
    last_suggestion = state.get(LAST_SUGGESTION_TIME)
    cooldown = settings.get(COOLDOWN_SECONDS, DEFAULT_COOLDOWN_SECONDS)
    if last_suggestion is not None and now - last_suggestion < cooldown:
        return COOLDOWN_ACTIVE
    return None


def record_check(state, position):
    """Return updated state for a baseline fix or a completed check."""
    coordinates = _coordinates(position)
    if coordinates is None:
        return state.copy()
    lat, lon = coordinates
    return {**state, LAST_CHECK_POSITION: {LATITUDE: lat, LONGITUDE: lon}}


def record_suggestion(state, now):
    """Return updated state when a suggestion is issued."""
    return {**state, LAST_SUGGESTION_TIME: now}
