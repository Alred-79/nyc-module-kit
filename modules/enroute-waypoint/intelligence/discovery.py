"""Run Discover checks for GPS updates and explicit agent requests."""

from .candidates import PLACE_ID, pick_suggestions
from .categories import related_categories
from .triggers import BASELINE_REQUIRED, NAVIGATION_ACTIVE, record_check, record_suggestion, suggestion_gate_reason


SUGGESTED_PLACE_IDS = "suggested_place_ids"
NO_RELATED_CATEGORIES = "no_related_categories"
NO_ELIGIBLE_CANDIDATES = "no_eligible_candidates"


def find_similar_places(
    reference_name, *, state, gps, now, opted_in, infer_categories, find_candidates,
    settings=None, user_requested=False,
):
    """Evaluate one Discover request and return suggestions, reason, and state.

    The backend GPS handler calls this directly with caller-owned trip state
    and no agent. Pass the returned state to the next call. ``now`` is in seconds.
    ``infer_categories(reference_name)`` returns a list of category strings and
    is called only on a category-map miss after the gates pass.

    The caller must bind ``find_candidates(categories)`` to the current
    position, remaining route, and detour limit. It returns place dictionaries
    with a ``category`` field (awaiting Person 2's contract).
    """
    reason = suggestion_gate_reason(state, gps, now, opted_in, settings, user_requested=user_requested)
    if reason is not None:
        if reason == BASELINE_REQUIRED:
            state = record_check(state, gps)
        return {"suggestions": [], "reason": reason, "state": state}

    state = record_check(state, gps)
    categories = related_categories(reference_name)
    if not categories:
        categories = infer_categories(reference_name)
    if not isinstance(categories, list) or not categories or any(
        not isinstance(category, str) or not category.strip() for category in categories
    ):
        return {"suggestions": [], "reason": NO_RELATED_CATEGORIES, "state": state}

    suggested_ids = state.get(SUGGESTED_PLACE_IDS, [])
    suggestions = pick_suggestions(find_candidates(categories), settings, suggested_ids)
    if not suggestions:
        return {"suggestions": [], "reason": NO_ELIGIBLE_CANDIDATES, "state": state}

    state = record_suggestion(state, now)
    state[SUGGESTED_PLACE_IDS] = [*suggested_ids, suggestions[0][PLACE_ID]]
    return {"suggestions": suggestions, "reason": None, "state": state}


class DiscoverySession:
    """Hold in-memory Discover state for one trip's agent tool."""

    def __init__(
        self, get_gps, get_now, get_opted_in, get_navigation_active, infer_categories,
        find_candidates, settings=None,
    ):
        self.get_gps = get_gps
        self.get_now = get_now
        self.get_opted_in = get_opted_in
        self.get_navigation_active = get_navigation_active
        self.infer_categories = infer_categories
        self.find_candidates = find_candidates
        self.settings = settings
        self.state = {}

    def find_similar_places(self, reference_name: str) -> list[dict]:
        """Find a related independent business for an explicit user request."""
        opted_in = self.get_opted_in()
        navigation_active = self.get_navigation_active()
        result = find_similar_places(
            reference_name,
            state={**self.state, NAVIGATION_ACTIVE: navigation_active},
            gps=self.get_gps(),
            now=self.get_now(),
            opted_in=opted_in,
            infer_categories=self.infer_categories,
            find_candidates=self.find_candidates,
            settings=self.settings,
            user_requested=True,
        )
        self.state = result["state"]
        return result["suggestions"]
