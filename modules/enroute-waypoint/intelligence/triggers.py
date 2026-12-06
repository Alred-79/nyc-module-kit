"""Decide when an opted-in pedestrian can be checked for suggestions."""

import math


LATITUDE = "lat"
LONGITUDE = "lon"
NAVIGATION_ACTIVE = "navigation_active"
LAST_CHECK_POSITION = "last_check_position"
LAST_SUGGESTION_TIME = "last_suggestion_time"
MOVEMENT_METERS = "movement_meters"
COOLDOWN_SECONDS = "cooldown_seconds"

# Initial movement and cooldown thresholds from the project spec.
DEFAULT_MOVEMENT_METERS = 200
DEFAULT_COOLDOWN_SECONDS = 120
EARTH_RADIUS_METERS = 6_371_000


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
    if not opted_in or not state.get(NAVIGATION_ACTIVE):
        return False
    current = _coordinates(current_position)
    previous = _coordinates(state.get(LAST_CHECK_POSITION))
    if current is None or previous is None:
        return False

    settings = settings if settings is not None else {}
    last_suggestion = state.get(LAST_SUGGESTION_TIME)
    cooldown = settings.get(COOLDOWN_SECONDS, DEFAULT_COOLDOWN_SECONDS)
    if last_suggestion is not None and now - last_suggestion < cooldown:
        return False
    minimum_distance = settings.get(MOVEMENT_METERS, DEFAULT_MOVEMENT_METERS)
    return haversine_meters(*previous, *current) >= minimum_distance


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
