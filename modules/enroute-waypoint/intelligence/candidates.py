"""Filter and rank nearby places for a single discovery trigger."""

import math


PLACE_ID = "place_id"
NAME = "name"
CATEGORY = "category"  # Discovery field pending Person 2's contract.
DETOUR_SECONDS = "detour_seconds"
IS_KNOWN_CHAIN = "is_known_chain"
RATING = "rating"
MAX_DETOUR_SECONDS = "max_detour_seconds"
DEFAULT_MAX_DETOUR_SECONDS = 300
MAX_CANDIDATES = 5


def _nonnegative_number(value):
    return (type(value) is int and value >= 0) or (
        type(value) is float and value >= 0 and math.isfinite(value)
    )


def filter_candidates(candidates, settings=None, already_suggested=()):
    """Return eligible candidates in input order."""
    settings = settings if settings is not None else {}
    max_detour = settings.get(MAX_DETOUR_SECONDS, DEFAULT_MAX_DETOUR_SECONDS)
    eligible = []
    seen_ids = set(already_suggested)
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        if any(
            not isinstance(candidate.get(field), str) or not candidate[field].strip()
            for field in (PLACE_ID, NAME, CATEGORY)
        ):
            continue
        # A false flag means no known chain match.
        place_id = candidate[PLACE_ID]
        if candidate.get(IS_KNOWN_CHAIN) is not False or place_id in seen_ids:
            continue
        detour = candidate.get(DETOUR_SECONDS)
        if _nonnegative_number(detour) and detour <= max_detour:
            eligible.append(candidate)
            seen_ids.add(place_id)
    return eligible


def _rank_key(candidate):
    rating = candidate.get(RATING)
    rating_key = -rating if _nonnegative_number(rating) else math.inf
    return candidate[IS_KNOWN_CHAIN], candidate[DETOUR_SECONDS], rating_key


def rank_candidates(candidates):
    """Stably rank candidates with valid chain and detour fields."""
    return sorted(candidates, key=_rank_key)


def pick_suggestions(candidates, settings=None, already_suggested=()):
    """Return zero or one suggestion from the top five eligible candidates."""
    eligible = filter_candidates(candidates, settings, already_suggested)
    shortlist = rank_candidates(eligible)[:MAX_CANDIDATES]
    return shortlist[:1]
