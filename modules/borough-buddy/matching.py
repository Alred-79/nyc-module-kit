"""Form groups of 4-6 compatible neighbours. Deterministic: same input, same output.

Ported from the team's TypeScript engine (findCandidateGroups).

Score weights (out of 100): proximity 35, interests 25, availability 25,
social preferences 10, budget 5.

Hard rules (a group breaking any of these is never suggested):
  - every member is an adult (18+), opted in and not suspended
  - every member belongs to the same building, when profiles carry building_id
  - the group is no larger than any member's own max_group_size
  - all members share at least one free time slot
  - every member can walk to the group's meeting area within their travel limit
  - nobody in the group has blocked anybody else in it
  - group size is between MIN_SIZE and MAX_SIZE

A resident is a dict with PRIVATE fields (home, availability, blocked, age).
Those never leave this file: a candidate group carries only IDs, shared tags,
shared time slots, scores, the lowest budget and a coarse meeting area.
"""
import math

DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
PARTS = ("morning", "afternoon", "evening")
ALL_SLOTS = tuple(f"{d}-{p}" for d in DAYS for p in PARTS)

WEIGHTS = {"proximity": 35, "interests": 25, "availability": 25, "social": 10, "budget": 5}
SCORE_PARTS = tuple(WEIGHTS)
MIN_SIZE = 4
MAX_SIZE = 6
MIN_SCORE = 40
AREA_ROUNDING = 0.005  # degrees, about 500 m, so homes cannot be worked out


def distance_km(a, b):
    """Straight-line distance in km between two {lat, lon} points."""
    rad = math.pi / 180
    d_lat = (b["lat"] - a["lat"]) * rad
    d_lon = (b["lon"] - a["lon"]) * rad
    h = math.sin(d_lat / 2) ** 2 + math.cos(a["lat"] * rad) * math.cos(b["lat"] * rad) * math.sin(d_lon / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def _centre(points):
    return {"lat": sum(p["lat"] for p in points) / len(points),
            "lon": sum(p["lon"] for p in points) / len(points)}


def ineligible_reason(r):
    """Why a resident cannot be matched at all, or None if they can."""
    if r["age"] < 18:
        return "under 18"
    if not r.get("opted_in"):
        return "not opted in"
    if r.get("suspended"):
        return "suspended"
    if not r.get("availability"):
        return "no free time slots"
    return None


class _Person:
    __slots__ = ("r", "id", "interests", "slots", "blocked")

    def __init__(self, r):
        self.r = r
        self.id = r["id"]
        self.interests = set(r.get("interests", ()))
        self.slots = set(r.get("availability", ()))
        self.blocked = set(r.get("blocked", ()))


def _blocks(a, b):
    return b.id in a.blocked or a.id in b.blocked


def _shared_slots(members):
    return [s for s in ALL_SLOTS if all(s in m.slots for m in members)]


def _pair_scores(a, b):
    """Each part from 0 to 1 for two people."""
    limit = min(a.r["max_travel_km"], b.r["max_travel_km"]) or 0.1
    proximity = max(0.0, 1 - distance_km(a.r["home"], b.r["home"]) / (2 * limit))
    common = len(a.interests & b.interests)
    union = len(a.interests) + len(b.interests) - common
    interests = common / union if union else 0.0
    smaller = min(len(a.slots), len(b.slots))
    availability = len(a.slots & b.slots) / smaller if smaller else 0.0
    va, vb = a.r.get("vibe", "any"), b.r.get("vibe", "any")
    social = 1.0 if va == vb else 0.75 if "any" in (va, vb) else 0.0
    top = max(a.r["budget_max"], b.r["budget_max"])
    budget = 1 - abs(a.r["budget_max"] - b.r["budget_max"]) / top if top else 1.0
    return {"proximity": proximity, "interests": interests, "availability": availability,
            "social": social, "budget": budget}


def _same_building(a, b):
    return a.r.get("building_id") == b.r.get("building_id")


def _size_cap(members):
    return min([MAX_SIZE] + [m.r.get("max_group_size", MAX_SIZE) for m in members])


def _pair_ok(a, b):
    """Hard rules that can be checked on a pair alone."""
    if _blocks(a, b) or not _same_building(a, b) or not (a.slots & b.slots):
        return False
    return distance_km(a.r["home"], b.r["home"]) <= a.r["max_travel_km"] + b.r["max_travel_km"]


def _round1(x):
    # Round half away from zero like JavaScript's Math.round for positive numbers.
    return math.floor(x * 10 + 0.5) / 10


class _ScoreCache:
    def __init__(self):
        self.pairs = {}

    def pair(self, a, b):
        key = (a.id, b.id) if a.id < b.id else (b.id, a.id)
        if key not in self.pairs:
            self.pairs[key] = _pair_scores(a, b)
        return self.pairs[key]

    def group(self, members):
        """Average of all pair scores, weighted, from 0 to 100."""
        sums = dict.fromkeys(SCORE_PARTS, 0.0)
        n = 0
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                s = self.pair(members[i], members[j])
                for k in SCORE_PARTS:
                    sums[k] += s[k]
                n += 1
        out = {k: _round1(100 * sums[k] / n) for k in SCORE_PARTS}
        out["total"] = _round1(sum(WEIGHTS[k] * sums[k] / n for k in SCORE_PARTS))
        return out


def _within_reach(members):
    mid = _centre([m.r["home"] for m in members])
    return all(distance_km(m.r["home"], mid) <= m.r["max_travel_km"] for m in members)


def group_violation(residents):
    """The first hard rule a group breaks, or None if it passes them all."""
    if not MIN_SIZE <= len(residents) <= MAX_SIZE:
        return f"size must be {MIN_SIZE}-{MAX_SIZE}"
    for r in residents:
        reason = ineligible_reason(r)
        if reason:
            return f"{r['id']} is {reason}"
    members = [_Person(r) for r in residents]
    if len({r.get("building_id") for r in residents}) > 1:
        return "members are in different buildings"
    if len(members) > _size_cap(members):
        return "group is larger than a member allows"
    for i in range(len(members)):
        for j in range(i + 1, len(members)):
            if _blocks(members[i], members[j]):
                return "a member has blocked another"
    if not _shared_slots(members):
        return "no shared time slot"
    mid = _centre([r["home"] for r in residents])
    for r in residents:
        if distance_km(r["home"], mid) > r["max_travel_km"]:
            return f"meeting area is too far for {r['id']}"
    return None


def _activity_tags(members, limit=3):
    counts = {}
    for m in members:
        for t in m.interests:
            counts[t] = counts.get(t, 0) + 1
    shared = [(t, c) for t, c in counts.items() if c * 2 >= len(members)]
    shared.sort(key=lambda tc: (-tc[1], tc[0]))
    return [t for t, _ in shared[:limit]]


def _stable_hash(text):
    """FNV-1a, two passes, same as the TypeScript version, so IDs match across apps."""
    out = ""
    for seed in (0x811C9DC5, 0x01000193):
        h = seed
        for ch in text:
            h ^= ord(ch)
            h = (h * 0x01000193) & 0xFFFFFFFF
        out += f"{h:08x}"
    return out[:12]


def _round_area(x):
    return round(round(x / AREA_ROUNDING) * AREA_ROUNDING, 3)


def _build(members, cache):
    member_ids = sorted(m.id for m in members)
    mid = _centre([m.r["home"] for m in members])
    return {
        "candidate_id": "cg_" + _stable_hash(",".join(member_ids)),
        "member_ids": member_ids,
        "activity_tags": _activity_tags(members),
        "time_slots": _shared_slots(members),
        "scores": cache.group(members),
        "budget_max": min(m.r["budget_max"] for m in members),
        "meeting_area": {"lat": _round_area(mid["lat"]), "lon": _round_area(mid["lon"])},
    }


def find_candidate_groups(residents, min_score=MIN_SCORE, max_size=MAX_SIZE, *, eligible_group=None):
    """Suggest non-overlapping groups of 4-6 people, best first.

    Each resident appears in at most one group. People who cannot be placed are
    left out; call unmatched() to see who and why.
    """
    max_size = max(MIN_SIZE, min(max_size, MAX_SIZE))
    pool = [_Person(r) for r in sorted(residents, key=lambda r: r["id"]) if ineligible_reason(r) is None]
    friends = {p.id: [] for p in pool}
    for i in range(len(pool)):
        for j in range(i + 1, len(pool)):
            if _pair_ok(pool[i], pool[j]):
                friends[pool[i].id].append(pool[j])
                friends[pool[j].id].append(pool[i])

    cache = _ScoreCache()
    taken = set()
    groups = []
    # Start with the people who have the fewest options, so they are not left out.
    seeds = sorted(pool, key=lambda p: (len(friends[p.id]), p.id))
    for seed in seeds:
        if seed.id in taken:
            continue
        group = [seed]
        while len(group) < min(max_size, _size_cap(group)):
            best, best_total = None, -1
            for c in friends[seed.id]:
                if c.id in taken or c in group:
                    continue
                if any(not _pair_ok(c, m) for m in group):
                    continue
                trial = group + [c]
                if len(trial) > _size_cap(trial):
                    continue
                if not _shared_slots(trial) or not _within_reach(trial):
                    continue
                total = cache.group(trial)["total"]
                if total <= best_total:
                    continue
                if eligible_group and len(trial) >= MIN_SIZE and not eligible_group(_build(trial, cache), False):
                    continue
                best, best_total = c, total  # ties keep the smaller ID
            if best is None:
                break
            if len(group) >= MIN_SIZE and best_total < min_score:
                break
            group.append(best)
        if len(group) >= MIN_SIZE and group_violation([m.r for m in group]) is None:
            candidate = _build(group, cache)
            if (candidate["scores"]["total"] >= min_score
                    and (eligible_group is None or eligible_group(candidate, True))):
                groups.append(candidate)
                taken.update(candidate["member_ids"])

    groups.sort(key=lambda g: (-g["scores"]["total"], g["candidate_id"]))
    return groups


def unmatched(residents, groups):
    """Who was not placed in a group, and why. For the team's debugging, not for users."""
    placed = {i for g in groups for i in g["member_ids"]}
    return {r["id"]: ineligible_reason(r) or "no compatible group nearby right now"
            for r in residents if r["id"] not in placed}
