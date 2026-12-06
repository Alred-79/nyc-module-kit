import math
import unittest

import intelligence.triggers as triggers


def position(meters):
    return {
        triggers.LATITUDE: 0,
        triggers.LONGITUDE: math.degrees(meters / triggers.EARTH_RADIUS_METERS),
    }


class Triggers(unittest.TestCase):
    def setUp(self):
        self.state = triggers.record_check({triggers.NAVIGATION_ACTIVE: True}, position(0))
        self.state = triggers.record_suggestion(self.state, 0)

    def test_haversine_distance(self):
        self.assertAlmostEqual(triggers.haversine_meters(0, 179, 0, -179), 222389.85, places=2)

    def test_not_opted_in(self):
        self.assertFalse(triggers.should_check_for_suggestions(self.state, position(250), 120, False))

    def test_navigation_inactive(self):
        self.state[triggers.NAVIGATION_ACTIVE] = False
        self.assertFalse(triggers.should_check_for_suggestions(self.state, position(250), 120, True))

    def test_moved_too_little(self):
        self.assertFalse(triggers.should_check_for_suggestions(self.state, position(199), 120, True))

    def test_cooldown_active(self):
        self.assertFalse(triggers.should_check_for_suggestions(self.state, position(250), 119, True))

    def test_exact_thresholds(self):
        self.assertTrue(triggers.should_check_for_suggestions(self.state, position(200), 120, True))

    def test_missing_or_invalid_gps(self):
        invalid_positions = (
            None, {}, [0, 0], {triggers.LATITUDE: 0},
            {triggers.LATITUDE: 91, triggers.LONGITUDE: 0},
            {triggers.LATITUDE: 0, triggers.LONGITUDE: float("nan")},
            {triggers.LATITUDE: 0, triggers.LONGITUDE: float("inf")},
            {triggers.LATITUDE: 0, triggers.LONGITUDE: 181},
            {triggers.LATITUDE: "0", triggers.LONGITUDE: 0},
        )
        for fix in invalid_positions:
            with self.subTest(fix=fix):
                self.assertFalse(triggers.should_check_for_suggestions(self.state, fix, 120, True))

    def test_long_walk_and_explicit_updates(self):
        initial = {triggers.NAVIGATION_ACTIVE: True}
        origin = position(0)
        state = triggers.record_check(initial, origin)
        origin.update(position(100))
        self.assertNotIn(triggers.LAST_CHECK_POSITION, initial)
        self.assertFalse(triggers.should_check_for_suggestions(initial, position(250), 0, True))
        self.assertTrue(triggers.should_check_for_suggestions(state, position(250), 0, True))
        self.assertEqual(state[triggers.LAST_CHECK_POSITION], position(0))
        state = triggers.record_suggestion(triggers.record_check(state, position(250)), 0)
        self.assertFalse(triggers.should_check_for_suggestions(state, position(350), 120, True))
        self.assertFalse(triggers.should_check_for_suggestions(state, position(500), 119, True))
        self.assertTrue(triggers.should_check_for_suggestions(state, position(500), 120, True))

    def test_custom_thresholds(self):
        settings = {triggers.MOVEMENT_METERS: 90, triggers.COOLDOWN_SECONDS: 30}
        self.assertTrue(triggers.should_check_for_suggestions(self.state, position(100), 30, True, settings))
