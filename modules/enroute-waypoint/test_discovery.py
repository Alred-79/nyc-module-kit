import math
import unittest
from unittest.mock import Mock

from intelligence.discovery import DiscoverySession, find_similar_places
from intelligence.triggers import EARTH_RADIUS_METERS, record_check, record_suggestion


def position(meters):
    return {"lat": 0, "lng": math.degrees(meters / EARTH_RADIUS_METERS)}


def place(place_id, detour=100, chain=False):
    return {
        "place_id": place_id, "name": place_id, "category": "independent cafe",
        "is_known_chain": chain, "detour_seconds": detour,
    }


class Discovery(unittest.TestCase):
    def setUp(self):
        self.infer = Mock(return_value=["independent cafe"])
        self.search = Mock(return_value=[place("first"), place("second", detour=150)])
        self.state = record_suggestion(record_check({"navigation_active": True}, position(0)), 0)

    def discover(self, gps, now=120, state=None, opted_in=True, reference="Starbucks", user_requested=False):
        return find_similar_places(
            reference, state=self.state if state is None else state, gps=gps, now=now,
            opted_in=opted_in, infer_categories=self.infer, find_candidates=self.search,
            user_requested=user_requested,
        )

    def test_first_failed_gate_skips_both_dependencies_and_leaves_state_unchanged(self):
        inactive = {**self.state, "navigation_active": False}
        cases = (
            (inactive, None, 1, False, "not_opted_in"),
            (inactive, None, 1, True, "navigation_inactive"),
            (self.state, None, 1, True, "invalid_gps"),
            (self.state, position(199), 1, True, "insufficient_movement"),
            (self.state, position(200), 119, True, "cooldown_active"),
        )
        for state, gps, now, opted_in, reason in cases:
            with self.subTest(reason=reason):
                result = self.discover(gps, now, state, opted_in, reference="unknown")
                self.assertEqual(result, {"suggestions": [], "reason": reason, "state": state})
        self.infer.assert_not_called()
        self.search.assert_not_called()

    def test_first_fix_records_baseline_and_immediate_next_fix_skips_dependencies(self):
        initial = {"navigation_active": True}
        baseline = self.discover(position(0), 0, initial, reference="unknown")
        self.assertEqual(baseline["suggestions"], [])
        self.assertEqual(baseline["reason"], "baseline_required")
        self.assertEqual(baseline["state"], {**initial, "last_check_position": position(0)})

        next_fix = self.discover(position(1), 1, baseline["state"], reference="unknown")
        self.assertEqual(next_fix, {
            "suggestions": [], "reason": "insufficient_movement", "state": baseline["state"],
        })
        self.infer.assert_not_called()
        self.search.assert_not_called()

    def test_known_category_skips_inference_and_filters_and_ranks(self):
        self.search.return_value = [
            place("chain", detour=1, chain=True), place("too-far", detour=301),
            place("farther", detour=300), place("nearest"),
        ]
        result = self.discover(position(200))
        self.infer.assert_not_called()
        self.search.assert_called_once_with(["independent cafe"])
        self.assertEqual(result["suggestions"], [place("nearest")])
        self.assertIsNone(result["reason"])

    def test_unknown_category_calls_inference_once_with_reference(self):
        self.discover(position(200), reference="Unknown place")
        self.infer.assert_called_once_with("Unknown place")
        self.search.assert_called_once_with(["independent cafe"])

    def test_empty_or_invalid_inference_skips_candidate_search(self):
        for categories in ([], None, "independent cafe", [4], [" "]):
            with self.subTest(categories=categories):
                self.infer.return_value = categories
                result = self.discover(position(200), reference="unknown")
                self.assertEqual(result["reason"], "no_related_categories")
                self.assertEqual(result["state"]["last_check_position"], position(200))
                self.assertEqual(result["state"]["last_suggestion_time"], 0)
        self.search.assert_not_called()

    def test_simulated_walk_updates_state_and_does_not_repeat_places(self):
        first = self.discover(position(250), 120)
        self.assertEqual(first["suggestions"], [place("first")])
        self.assertEqual(first["state"]["last_check_position"], position(250))
        self.assertEqual(first["state"]["last_suggestion_time"], 120)
        self.assertEqual(first["state"]["suggested_place_ids"], ["first"])

        waiting = self.discover(position(500), 239, first["state"])
        self.assertEqual(waiting["reason"], "cooldown_active")
        self.assertEqual(waiting["state"], first["state"])
        self.search.assert_called_once()

        second = self.discover(position(500), 240, waiting["state"])
        self.assertEqual(second["suggestions"], [place("second", detour=150)])
        self.assertEqual(second["state"]["last_suggestion_time"], 240)
        self.assertEqual(second["state"]["suggested_place_ids"], ["first", "second"])
        self.assertEqual(first["state"]["suggested_place_ids"], ["first"])

        exhausted = self.discover(position(750), 360, second["state"])
        self.assertEqual(exhausted["suggestions"], [])
        self.assertEqual(exhausted["reason"], "no_eligible_candidates")
        self.assertEqual(exhausted["state"]["last_check_position"], position(750))
        self.assertEqual(exhausted["state"]["last_suggestion_time"], 240)

    def test_explicit_request_skips_movement_and_cooldown_but_still_filters(self):
        self.search.return_value = [
            place("chain", chain=True), place("too-far", detour=301),
            place("repeat", detour=1), place("best"), place("other", detour=150),
        ]
        state = {**self.state, "suggested_place_ids": ["repeat"]}
        result = self.discover(position(0), 1, state, user_requested=True)
        self.assertEqual(result["suggestions"], [place("best")])
        self.assertEqual(result["state"]["last_suggestion_time"], 1)

    def test_explicit_request_still_checks_opt_in_navigation_and_gps(self):
        self.assertEqual(self.discover(None, opted_in=False, user_requested=True)["reason"], "not_opted_in")
        inactive = {**self.state, "navigation_active": False}
        self.assertEqual(self.discover(None, state=inactive, user_requested=True)["reason"], "navigation_inactive")
        self.assertEqual(self.discover(None, user_requested=True)["reason"], "invalid_gps")
        self.infer.assert_not_called()
        self.search.assert_not_called()

    def test_session_tool_returns_only_suggestions_and_keeps_trip_state(self):
        session = DiscoverySession(
            lambda: position(0), lambda: 10, lambda: True, lambda: True, self.infer, self.search,
        )
        self.assertEqual(session.find_similar_places("Starbucks"), [place("first")])
        self.assertEqual(session.find_similar_places("Starbucks"), [place("second", detour=150)])
        self.assertEqual(session.find_similar_places("Starbucks"), [])
        self.assertEqual(session.state["last_suggestion_time"], 10)
        self.assertEqual(session.state["suggested_place_ids"], ["first", "second"])
        self.infer.assert_not_called()
