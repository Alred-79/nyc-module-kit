"""Check photo observations against a verified route instruction."""

import json

from .triggers import _coordinates


# Shared intake vocabulary and the See response contract.
UNKNOWN = "UNKNOWN"
STREET_SIGNS = "street_signs"
LANDMARKS = "landmarks"
BUSINESSES = "businesses"
IMAGE_QUALITY = "image_quality"
OBSERVATION_FIELDS = (STREET_SIGNS, LANDMARKS, BUSINESSES)
CLEAR = "clear"
STREET_NAME = "street_name"
DIRECTION_ICON = "direction_icon"
STATUS = "status"
OBSERVED = "observed"
EXPLANATION = "explanation"
FALLBACK = "fallback"
SUPPORTED = "supported"
UNSUPPORTED = "unsupported"
MATCH_MESSAGE = "A street sign in the photo matches the street in your route."
FALLBACK_MESSAGE = "I can't confirm this from the photo. Follow the map."
STREET_SUFFIXES = {"st": "street", "ave": "avenue"}
OPEN_OBJECT = "{"
PERIOD = "."


def _observation_object(model_text):
    """Read one JSON object from a reply that may also contain prose."""
    if not isinstance(model_text, str):
        return {}
    start = model_text.find(OPEN_OBJECT)
    if start < 0:
        return {}
    try:
        payload, end = json.JSONDecoder().raw_decode(model_text, start)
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
    return tuple(words)


def validate_vision_result(model_text, verified_instruction, gps):
    """Use a verified mapping with street_name/direction_icon and GPS with lat/lng.

    The observed lists contain verbatim model-reported data. Only a whole
    street-sign match can support the verified route instruction.
    """
    payload = _observation_object(model_text)
    observed = {field: [] for field in OBSERVATION_FIELDS}
    observed[IMAGE_QUALITY] = UNKNOWN
    result = {
        STATUS: UNSUPPORTED,
        OBSERVED: observed,
        EXPLANATION: FALLBACK_MESSAGE,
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
    if quality.strip().casefold() != CLEAR or _coordinates(gps) is None:
        return result
    if not isinstance(verified_instruction, dict):
        return result

    street = _street_key(verified_instruction.get(STREET_NAME))
    if not street or not any(_street_key(sign) == street for sign in observed[STREET_SIGNS]):
        return result

    return {
        STATUS: SUPPORTED,
        OBSERVED: observed,
        EXPLANATION: MATCH_MESSAGE,
        DIRECTION_ICON: verified_instruction.get(DIRECTION_ICON),
        FALLBACK: False,
    }
