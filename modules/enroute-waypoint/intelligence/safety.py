"""Check photo observations against a verified route instruction."""

import json
import re

from .triggers import _coordinates


# Shared intake vocabulary and the See response contract.
UNKNOWN = "UNKNOWN"
STREET_SIGNS = "street_signs"
LANDMARKS = "landmarks"
BUSINESSES = "businesses"
IMAGE_QUALITY = "image_quality"
SCENE = "scene"
OBSERVATION_FIELDS = (STREET_SIGNS, LANDMARKS, BUSINESSES)
CLEAR = "clear"
STREET_NAME = "street_name"
DIRECTION_ICON = "direction_icon"
STATUS = "status"
OBSERVED = "observed"
EXPLANATION = "explanation"
FALLBACK = "fallback"
DESCRIPTION = "description"
SUPPORTED = "supported"
UNSUPPORTED = "unsupported"
MATCH_MESSAGE = "A street sign in the photo matches the street in your route."
FALLBACK_MESSAGE = "I can't confirm this from the photo. Follow the map."
STREET_SUFFIXES = {"st": "street", "ave": "avenue"}
STREET_PREFIXES = {"e": "east", "w": "west", "n": "north", "s": "south"}
SHARED_NAME = " / "  # OpenStreetMap: "Union Square West / Broadway" is one street with two names
OPEN_OBJECT = "{"
PERIOD = "."
MAX_SCENE_CHARS = 100
# A scene is a name or a kind of place. Anything that could read as a direction or safety advice is dropped.
ADVICE_WORDS = re.compile(
    r"\b(left|right|turn\w*|go|going|head|heading|walk|follow\w*|continue|proceed|take|cross|crossing|"
    r"safe\w*|unsafe|danger\w*|clear to|ignore)\b", re.IGNORECASE)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _observation_object(model_text):
    """Read one JSON object from a reply that may also contain prose."""
    if not isinstance(model_text, str):
        return {}
    start = model_text.find(OPEN_OBJECT)
    if start < 0:
        return {}
    try:
        payload, end = json.JSONDecoder(object_pairs_hook=_unique_object).raw_decode(model_text, start)
    except (ValueError, RecursionError):
        return {}
    # An additional object makes it ambiguous which report to trust.
    return payload if OPEN_OBJECT not in model_text[end:] else {}


def _street_key(value):
    if not isinstance(value, str):
        return ()
    words = value.casefold().split()
    if not words or words == [UNKNOWN.casefold()]:
        return ()
    suffix = words[-1].removesuffix(PERIOD)
    words[-1] = STREET_SUFFIXES.get(suffix, suffix)
    # In "E St" the E is the entire name, so it is not a directional prefix.
    if len(words) > 2 or (len(words) == 2 and words[-1] not in STREET_SUFFIXES.values()):
        prefix = words[0].removesuffix(PERIOD)
        words[0] = STREET_PREFIXES.get(prefix, prefix)
    # City signs say "E 16 St" where maps say "East 16th Street".
    return tuple(re.sub(r"^(\d+)(st|nd|rd|th)$", r"\1", word) for word in words)


def _street_keys(name):
    """Comparable forms of a route's street name; more than one when the street has two names."""
    parts = name.split(SHARED_NAME) if isinstance(name, str) else []
    return {key for key in map(_street_key, parts) if key}


def _description(scene):
    """One sentence about what the photo shows, or None. It never supports a route step."""
    if not isinstance(scene, str):
        return None
    scene = scene.strip().rstrip(PERIOD)
    if (not scene or scene.casefold() == UNKNOWN.casefold() or len(scene) > MAX_SCENE_CHARS
            or not scene.isprintable() or ADVICE_WORDS.search(scene)):
        return None
    return f"This looks like {scene}."


def validate_vision_result(model_text, verified_instruction, gps):
    """Use a verified mapping with street_name/direction_icon and GPS with lat/lng.

    The observed lists contain verbatim model-reported data. Only a whole
    street-sign match can support the verified route instruction. The
    description only says what the photo seems to show.
    """
    payload = _observation_object(model_text)
    observed = {field: [] for field in OBSERVATION_FIELDS}
    observed[IMAGE_QUALITY] = UNKNOWN
    result = {
        STATUS: UNSUPPORTED,
        OBSERVED: observed,
        EXPLANATION: FALLBACK_MESSAGE,
        DESCRIPTION: None,
        DIRECTION_ICON: None,
        FALLBACK: True,
    }

    quality = payload.get(IMAGE_QUALITY)
    if not isinstance(quality, str) or any(
        not isinstance(payload.get(field), list)
        or any(not isinstance(item, str) for item in payload[field])
        for field in OBSERVATION_FIELDS
    ):
        return result

    # Preserve quotes exactly. Normalize only the values used for comparison.
    observed.update({field: payload[field] for field in OBSERVATION_FIELDS})
    observed[IMAGE_QUALITY] = quality if quality.strip() else UNKNOWN
    if _coordinates(gps) is None:
        return result
    result[DESCRIPTION] = _description(payload.get(SCENE))
    if quality.strip().casefold() != CLEAR:
        return result
    if not isinstance(verified_instruction, dict):
        return result

    streets = _street_keys(verified_instruction.get(STREET_NAME))
    if not any(_street_key(sign) in streets for sign in observed[STREET_SIGNS]):
        return result

    return {
        STATUS: SUPPORTED,
        OBSERVED: observed,
        EXPLANATION: MATCH_MESSAGE,
        DESCRIPTION: result[DESCRIPTION],
        DIRECTION_ICON: verified_instruction.get(DIRECTION_ICON),
        FALLBACK: False,
    }
