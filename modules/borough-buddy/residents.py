"""Made-up New Brunswick, NJ residents for testing. No real people.

The same seed always gives the same residents.
"""
from matching import ALL_SLOTS, DAYS, PARTS

# Rough box around downtown New Brunswick and the College Avenue campus.
NEW_BRUNSWICK = {"lat": (40.486, 40.503), "lon": (-74.458, -74.438)}

INTERESTS = [
    "board games", "running", "coffee", "art", "live music", "cooking", "books", "film", "yoga",
    "photography", "volunteering", "dogs", "chess", "hiking", "comedy", "gardening", "basketball", "trivia",
]

# Common patterns, so overlaps happen the way they would in real life.
SCHEDULES = [
    [f"{d}-evening" for d in DAYS[:5]],
    [f"{d}-{p}" for d in ("sat", "sun") for p in PARTS],
    [f"{d}-{p}" for d in ("sat", "sun") for p in ("morning", "afternoon")],
    [f"{d}-evening" for d in DAYS],
]


class _Rng:
    """Small seeded random number generator (mulberry32), same as the TypeScript one."""

    def __init__(self, seed):
        self.s = seed & 0xFFFFFFFF

    def next(self):
        self.s = (self.s + 0x6D2B79F5) & 0xFFFFFFFF
        t = self.s
        t = _imul(t ^ (t >> 15), t | 1)
        t ^= (t + _imul(t ^ (t >> 7), t | 61)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296

    def int(self, lo, hi):
        return lo + int(self.next() * (hi - lo + 1))

    def pick(self, xs):
        return xs[int(self.next() * len(xs))]

    def sample(self, xs, k):
        copy = list(xs)
        for i in range(len(copy) - 1, 0, -1):
            j = int(self.next() * (i + 1))
            copy[i], copy[j] = copy[j], copy[i]
        return copy[:k]

    def between(self, lo, hi):
        return round(lo + self.next() * (hi - lo), 5)


def _imul(a, b):
    return (a * b) & 0xFFFFFFFF


def make_residents(n=120, seed=7):
    rng = _Rng(seed)
    people = []
    for i in range(n):
        base = rng.pick(SCHEDULES)
        slots = set(rng.sample(base, max(2, len(base) * 2 // 3)))
        slots.update(rng.sample(ALL_SLOTS, rng.int(0, 2)))
        people.append({
            "id": f"r{i:04d}",
            "age": rng.int(22, 35),
            "home": {"lat": rng.between(*NEW_BRUNSWICK["lat"]), "lon": rng.between(*NEW_BRUNSWICK["lon"])},
            "interests": sorted(rng.sample(INTERESTS, rng.int(3, 6))),
            "availability": [s for s in ALL_SLOTS if s in slots],
            "budget_max": rng.pick([0, 0, 10, 20, 20, 40]),
            "max_travel_km": rng.pick([0.8, 1.0, 1.2, 1.5]),
            "vibe": rng.pick(["quiet", "lively", "any", "any"]),
            "opted_in": True,
            "suspended": False,
            "blocked": [],
        })
    return people
