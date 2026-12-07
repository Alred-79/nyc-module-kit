"""Detour maths, the detour limit and ranking. Pure functions; routing calls are injected.

detour = time(origin -> stop -> destination) - time(origin -> destination)
"""
from . import geo

DEFAULT_MAX_DETOUR_SECONDS = 300
MAX_RESULTS = 3            # options returned to the agent and the app
SHORTLIST_SIZE = 8         # candidates sent to the routing API (cost bound)
PREFILTER_FACTOR = 2.0     # drop candidates whose straight-line estimate exceeds 2x the limit
DETOUR_BUCKET_SECONDS = 120
GRADE_ORDER = {"A": 0, "B": 1, "C": 2}


def calculate_detour(direct_seconds, first_leg_seconds, second_leg_seconds):
    """Extra walking seconds for a stop. Never negative: a stop cannot beat the direct route,
    but separate routing calls can disagree by a few seconds."""
    return max(0, first_leg_seconds + second_leg_seconds - direct_seconds)


def grade_meets(grade, minimum):
    """True if a letter grade is at least the minimum. Unknown grades never meet a minimum."""
    if minimum is None:
        return True
    return grade in GRADE_ORDER and GRADE_ORDER[grade] <= GRADE_ORDER[minimum]


def shortlist(candidates, origin, destination, max_detour_seconds, size=SHORTLIST_SIZE):
    """Cheap pre-filter before paying for routing: order by straight-line detour estimate,
    drop the clearly-too-far, keep at most `size`."""
    scored = []
    for c in candidates:
        est = geo.estimated_detour_seconds(origin, (c["lat"], c["lng"]), destination)
        if est <= max_detour_seconds * PREFILTER_FACTOR:
            scored.append((est, c))
    scored.sort(key=lambda pair: pair[0])
    return [c for _, c in scored[:size]]


def apply_detours(candidates, direct_seconds, legs, max_detour_seconds):
    """Attach detour_seconds and keep only candidates within the limit.

    legs maps place_id -> (origin_to_stop_seconds, stop_to_destination_seconds); a missing
    entry means the routing API found no walking route, so the candidate is dropped.
    """
    kept = []
    for c in candidates:
        pair = legs.get(c["place_id"])
        if pair is None or None in pair:
            continue
        detour = calculate_detour(direct_seconds, pair[0], pair[1])
        if detour <= max_detour_seconds:
            kept.append({**c, "detour_seconds": int(round(detour))})
    return kept


def rank_key(c):
    """Known chains last; then detour in 2-minute buckets; then higher rating; then better grade.
    Missing ratings and grades sort after known ones; nothing is filled in."""
    rating = c.get("rating")
    return (
        bool(c.get("is_known_chain")),
        c["detour_seconds"] // DETOUR_BUCKET_SECONDS,
        -rating if isinstance(rating, (int, float)) else 1,
        GRADE_ORDER.get(c.get("inspection_grade"), 3),
        c["detour_seconds"],
    )


def rank(candidates, limit=MAX_RESULTS):
    return sorted(candidates, key=rank_key)[:limit]
