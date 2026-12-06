import json
import unittest

from residents import make_residents
from service import MIN_OPTED_IN, Service, window_slot

SAT = ["2026-12-12T14:00:00", "2026-12-12T16:00:00"]  # a Saturday afternoon


def setup(n, circle=None):
    s = Service()
    people = make_residents(60)
    for p in people:
        p["availability"] = sorted(set(p["availability"]) | {"sat-afternoon"})
        p["home"] = {"lat": 40.494 + (int(p["id"][1:]) % 5) * 0.001, "lon": -74.447}
        s.register_profile(p)
    for p in people[:n]:
        s.post_intent({"intent_id": "i_" + p["id"], "user_id": p["id"], "activity": "board games",
                       "area": "nb-downtown", "window": SAT, "group_size": {"min": 4, "max": 6},
                       "constraints": {"free_only": True}, "circle_id": circle})
    return s, people


class Service15PersonRule(unittest.TestCase):
    def test_window_slot(self):
        self.assertEqual(window_slot(SAT), "sat-afternoon")

    def test_fewer_than_15_means_no_group(self):
        s, _ = setup(MIN_OPTED_IN - 1)
        self.assertEqual(s.form_groups(), [])
        self.assertIn("14 of 15", s.log[-1])

    def test_15_or_more_forms_groups_with_a_venue(self):
        s, people = setup(18)
        plans = s.form_groups()
        self.assertTrue(plans)
        for plan in plans:
            self.assertEqual(plan["kind"], "meetup")
            self.assertEqual(plan["version"], 1)
            self.assertEqual(plan["status"], "proposed")
            self.assertTrue(4 <= len(plan["participants"]) <= 6)
            self.assertTrue(plan["venue_id"])
        user = plans[0]["participants"][0]
        self.assertEqual(s.list_matches(user), [plans[0]])
        text = json.dumps(s.list_matches(user))
        for word in ("home", "blocked", "availability", '"age"'):
            self.assertNotIn(word, text)

    def test_demo_circle_is_exempt_and_logged(self):
        s, _ = setup(4, circle="builders")
        self.assertEqual(len(s.form_groups()), 1)
        self.assertIn("exempt", s.log[0])

    def test_not_opted_in_cannot_post(self):
        s, people = setup(0)
        people[0]["opted_in"] = False
        reply = s.post_intent({"intent_id": "x", "user_id": people[0]["id"], "activity": "a",
                               "area": "b", "window": SAT})
        self.assertEqual(reply["status"], "unknown")


if __name__ == "__main__":
    unittest.main()
