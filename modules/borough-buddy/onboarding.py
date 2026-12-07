"""Turn a resident API onboarding record into a coordinator matching profile.

Boundary (see BOUNDARY.md): the resident API owns sign-in, building
membership, names, apartment numbers and the raw onboarding form. It sends the
Python coordinator only what matching needs, keyed by the signed-in user's
UUID. This file checks those fields and applies the hard rules *before* the
weighted matcher ever scores anyone:

  consent  -> opted in, and agreed to the current consent version
  adult    -> the resident attested 18+ (no birth date is collected)
  blocks   -> host-supplied list of blocked user IDs, both directions honoured
  time     -> availability windows become the matcher's day/part slots
  access   -> accessibility needs become hard venue requirements
  walking  -> walking minutes become a travel limit from the *building* point

The home point is the verified building location, never an apartment, so the
matcher's 500 m meeting-area rounding cannot reveal anything new.
Standard library only.
"""
from matching import DAYS

CONSENT_VERSION = "2026-12-01"
WALK_METRES_PER_MINUTE = 80  # same pace the resident database uses

# Resident app weekday numbers start on Sunday (JavaScript getDay()).
_WEEKDAY = {0: "sun", 1: "mon", 2: "tue", 3: "wed", 4: "thu", 5: "fri", 6: "sat"}
# Building-local minutes for each part of the day the matcher uses.
PART_MINUTES = {"morning": (8 * 60, 12 * 60), "afternoon": (12 * 60, 17 * 60),
                "evening": (17 * 60, 22 * 60)}
MIN_OVERLAP_MINUTES = 60

# Resident app interest ids -> matcher / venue catalog tags. Only exact
# equivalents are renamed; the rest pass through unchanged (a venue simply
# scores no activity fit for them) rather than guessing a near match.
INTEREST_TAGS = {
    "coffee": "coffee", "walking": "walking", "running": "running",
    "board-games": "board games", "books": "books", "cooking": "cooking", "art": "art",
    "music": "live music", "fitness": "fitness", "food": "food", "gardening": "gardening",
    "photography": "photography", "movies": "film", "crafts": "crafts",
}
ACCESSIBILITY_NEEDS = ("step-free", "low-sensory", "hearing-support", "nearby-restroom")
SOCIAL_STYLES = ("easygoing", "thoughtful", "energetic", "curious")

# Fields the coordinator accepts. Anything else (first name, email, apartment,
# free text, feedback) is refused rather than silently dropped, so a host bug
# that starts sending private data fails loudly in tests.
ALLOWED_FIELDS = {
    "isAdult", "optedInToPlanning", "consentVersion", "interests", "accessibilityNeeds",
    "socialStyle", "availability", "maxGroupSize", "maxWalkMinutes",
}


class OnboardingRejected(ValueError):
    """The record cannot become a matching profile. ``code`` is safe to log."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def availability_slots(windows):
    """Map weekly windows to matcher slots such as "sat-afternoon".

    A window counts for a part of the day when it overlaps it by at least an
    hour, so "free after 3 pm on Saturday" gives sat-afternoon and sat-evening.
    """
    slots = set()
    for window in windows:
        if not isinstance(window, dict):
            raise OnboardingRejected("invalid_availability")
        day, start, end = window.get("weekday"), window.get("startMinute"), window.get("endMinute")
        if (type(day) is not int or day not in _WEEKDAY or type(start) is not int
                or type(end) is not int or not 0 <= start < end <= 1440):
            raise OnboardingRejected("invalid_availability")
        for part, (lo, hi) in PART_MINUTES.items():
            if min(end, hi) - max(start, lo) >= MIN_OVERLAP_MINUTES:
                slots.add(f"{_WEEKDAY[day]}-{part}")
    order = {f"{d}-{p}": i for i, (d, p) in enumerate((d, p) for d in DAYS for p in PART_MINUTES)}
    return sorted(slots, key=order.__getitem__)


def profile_from_onboarding(user_id, onboarding, building, *, blocked_ids=(), suspended=False,
                            consent_version=CONSENT_VERSION):
    """Return a matcher profile or raise OnboardingRejected with a safe code.

    ``building`` is the host's verified record for the caller's one active
    membership: {"building_id", "lat", "lon"}. The caller cannot choose it.
    """
    if not isinstance(user_id, str) or not user_id:
        raise OnboardingRejected("missing_user")
    if not isinstance(onboarding, dict):
        raise OnboardingRejected("invalid_onboarding")
    if set(onboarding) - ALLOWED_FIELDS:
        raise OnboardingRejected("unexpected_private_field")
    if not isinstance(building, dict) or not building.get("building_id"):
        raise OnboardingRejected("no_active_building")
    try:
        home = {"lat": float(building["lat"]), "lon": float(building["lon"])}
    except (KeyError, TypeError, ValueError):
        raise OnboardingRejected("no_verified_building_location") from None

    # Hard rules first: nothing below runs for someone who cannot be matched.
    if onboarding.get("isAdult") is not True:
        raise OnboardingRejected("adult_attestation_required")
    if onboarding.get("optedInToPlanning") is not True:
        raise OnboardingRejected("not_opted_in")
    if onboarding.get("consentVersion") != consent_version:
        raise OnboardingRejected("consent_outdated")

    interests = onboarding.get("interests")
    if (not isinstance(interests, list) or not 2 <= len(interests) <= 8
            or any(i not in INTEREST_TAGS for i in interests)):
        raise OnboardingRejected("invalid_interests")
    needs = onboarding.get("accessibilityNeeds", [])
    if not isinstance(needs, list) or any(n not in ACCESSIBILITY_NEEDS for n in needs):
        raise OnboardingRejected("invalid_accessibility")
    style = onboarding.get("socialStyle")
    if style not in SOCIAL_STYLES:
        raise OnboardingRejected("invalid_social_style")
    windows = onboarding.get("availability")
    if not isinstance(windows, list) or not 1 <= len(windows) <= 14:
        raise OnboardingRejected("invalid_availability")
    slots = availability_slots(windows)
    if not slots:
        raise OnboardingRejected("no_matchable_time")
    walk = onboarding.get("maxWalkMinutes", 15)
    group = onboarding.get("maxGroupSize", 8)
    if type(walk) is not int or not 5 <= walk <= 30:
        raise OnboardingRejected("invalid_walk_limit")
    if type(group) is not int or not 4 <= group <= 15:
        raise OnboardingRejected("invalid_group_size")
    if not isinstance(blocked_ids, (list, tuple, set, frozenset)) or any(
            not isinstance(b, str) for b in blocked_ids):
        raise OnboardingRejected("invalid_blocks")

    return {
        "id": user_id,
        "building_id": str(building["building_id"]),
        # Attestation only: no birth date is collected, so the matcher's age
        # check sees the minimum adult age for anyone who attested.
        "age": 18,
        "opted_in": True,
        "suspended": bool(suspended),
        "home": home,
        "max_travel_km": round(walk * WALK_METRES_PER_MINUTE / 1000, 2),
        "interests": sorted({INTEREST_TAGS[i] for i in interests}),
        "availability": slots,
        "availability_windows": [
            (w["weekday"], w["startMinute"], w["endMinute"]) for w in windows
        ],
        "vibe": style,
        "budget_max": 0,  # every Borough Buddy meetup is free
        "accessibility": sorted(set(needs)),
        "max_group_size": group,
        "blocked": sorted(set(blocked_ids) - {user_id}),
    }
