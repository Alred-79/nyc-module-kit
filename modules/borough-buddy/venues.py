"""Pick reviewed free public places for a group to meet. Deterministic.

Score (out of 100): distance 50, activity fit 30, opening-hours fit 20.
Hard rules: free, open at the chosen time slot (part of day, and not a weekday
in closed_days or a slot in closed_slots), within walking distance of the
group's meeting area, indoor or step-free when the group asks for it. Weather is
not ranked because no forecast feed is implemented.

Input is a candidate group from matching.find_candidate_groups (no private data).
Output carries public venue fields only.
"""
import json
from pathlib import Path

from matching import distance_km

VENUES_FILE = Path(__file__).with_name("venues.json")
WEIGHTS = {"distance": 50, "activity": 30, "open": 20}
MAX_WALK_KM = 1.5
PUBLIC_FIELDS = ("venue_id", "name", "kind", "lat", "lon", "indoor", "note")


def load_venues(path=VENUES_FILE):
    return json.loads(Path(path).read_text(encoding="utf-8"))["venues"]


DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _part(slot):
    return slot.split("-", 1)[1]


def _day(slot):
    return slot.split("-", 1)[0]


def is_open(venue, slot):
    """Open in this part of the day, not on a closed weekday, and not a closed slot.

    closed_days lists whole weekdays ("mon"); closed_slots lists single slots
    ("fri-evening") for venues that close early on some days.
    """
    if _day(slot) in (venue.get("closed_days") or ()):
        return False
    if slot in (venue.get("closed_slots") or ()):
        return False
    return bool(venue.get("open", {}).get(_part(slot)))


def find_suitable_venues(group, venues=None, slot=None, max_km=MAX_WALK_KM,
                         need_indoor=False, need_step_free=False, limit=3):
    """Best venues for a group, best first.

    slot: a time slot like "sat-afternoon". If None, each venue is tried at the
    group's shared slots in week order and the first one it is open for is used.
    Each result: public venue fields plus slot, distance_km, score and why.
    """
    venues = load_venues() if venues is None else venues
    tags = set(group.get("activity_tags", ()))
    slots = [slot] if slot else list(group.get("time_slots", ()))
    centre = group["meeting_area"]
    results = []
    for v in venues:
        if (not v.get("free", False) or v.get("verified") is not True
                or v.get("opening_hours_verified") is not True):
            continue
        if need_indoor and not v.get("indoor"):
            continue
        if need_step_free and v.get("step_free") is not True:
            continue
        when = next((s for s in slots if is_open(v, s)), None)
        if when is None:
            continue
        d = distance_km(centre, v)
        if d > max_km:
            continue
        fit = len(tags & set(v.get("good_for", ()))) / len(tags) if tags else 0.0
        parts = {"distance": 1 - d / max_km, "activity": fit, "open": 1.0}
        score = round(sum(WEIGHTS[k] * parts[k] for k in WEIGHTS), 1)
        why = [f"{d:.1f} km from the group's area", f"open {when.replace('-', ' ')}"]
        shared = sorted(tags & set(v.get("good_for", ())))
        if shared:
            why.append("good for " + ", ".join(shared))
        if v.get("indoor"):
            why.append("indoors")
        result = {k: v[k] for k in PUBLIC_FIELDS if k in v}
        result.update(slot=when, distance_km=round(d, 2), score=score, why=why)
        results.append(result)
    results.sort(key=lambda r: (-r["score"], r["venue_id"]))
    return results[:limit]
