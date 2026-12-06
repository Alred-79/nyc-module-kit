import json
import time
import unittest

from matching import (MAX_SIZE, MIN_SIZE, WEIGHTS, distance_km, find_candidate_groups,
                      group_violation, unmatched)
from residents import make_residents


def person(i, **change):
    p = {"id": f"t{i:02d}", "age": 28, "home": {"lat": 40.494, "lon": -74.447},
         "interests": ["coffee", "books"], "availability": ["sat-afternoon"], "budget_max": 0,
         "max_travel_km": 1, "vibe": "any", "opted_in": True, "suspended": False, "blocked": []}
    p.update(change)
    return p


def shuffle(xs, seed):
    out, s = list(xs), seed
    for i in range(len(out) - 1, 0, -1):
        s = (s * 1103515245 + 12345) % 2147483648
        j = s % (i + 1)
        out[i], out[j] = out[j], out[i]
    return out


class WithManyResidents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        by_id = {r["id"]: r for r in make_residents(150)}
        by_id["r0003"]["age"] = 17
        by_id["r0004"]["opted_in"] = False
        by_id["r0005"]["suspended"] = True
        by_id["r0006"]["availability"] = []
        by_id["r0007"]["home"] = {"lat": 40.35, "lon": -74.66}  # Princeton, far away
        ids = list(by_id)
        cls.blocked_pairs = []
        for k in range(20):
            a, b = ids[(k * 37 + 11) % len(ids)], ids[(k * 53 + 29) % len(ids)]
            if a != b:
                by_id[a]["blocked"] = by_id[a]["blocked"] + [b]
                cls.blocked_pairs.append((a, b))
        cls.residents = list(by_id.values())
        cls.groups = find_candidate_groups(cls.residents)

    def test_places_most_people(self):
        placed = sum(len(g["member_ids"]) for g in self.groups)
        self.assertGreater(placed, 0.8 * len(self.residents))

    def test_every_group_follows_the_hard_rules(self):
        by_id = {r["id"]: r for r in self.residents}
        for g in self.groups:
            members = [by_id[i] for i in g["member_ids"]]
            self.assertIsNone(group_violation(members))
            self.assertTrue(MIN_SIZE <= len(members) <= MAX_SIZE)
            self.assertTrue(g["time_slots"])

    def test_nobody_in_two_groups(self):
        ids = [i for g in self.groups for i in g["member_ids"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_never_puts_blocked_pairs_together(self):
        for g in self.groups:
            for a, b in self.blocked_pairs:
                self.assertFalse(a in g["member_ids"] and b in g["member_ids"])

    def test_leaves_out_ineligible_people_with_a_reason(self):
        why = unmatched(self.residents, self.groups)
        self.assertEqual(why["r0003"], "under 18")
        self.assertEqual(why["r0004"], "not opted in")
        self.assertEqual(why["r0005"], "suspended")
        self.assertEqual(why["r0006"], "no free time slots")
        self.assertIn("r0007", why)

    def test_best_groups_first_scores_0_to_100(self):
        totals = [g["scores"]["total"] for g in self.groups]
        self.assertEqual(totals, sorted(totals, reverse=True))
        for g in self.groups:
            self.assertTrue(0 <= g["scores"]["total"] <= 100)
            self.assertEqual(sorted(g["scores"]), sorted(list(WEIGHTS) + ["total"]))

    def test_same_answer_whatever_the_order(self):
        self.assertEqual(find_candidate_groups(shuffle(self.residents, 99)), self.groups)

    def test_never_returns_private_details(self):
        homes = {(r["home"]["lat"], r["home"]["lon"]) for r in self.residents}
        for g in self.groups:
            self.assertEqual(sorted(g), ["activity_tags", "budget_max", "candidate_id", "meeting_area",
                                         "member_ids", "scores", "time_slots"])
            text = json.dumps(g)
            for word in ("home", "blocked", '"age"'):
                self.assertNotIn(word, text)
            area = g["meeting_area"]
            self.assertNotIn((area["lat"], area["lon"]), homes)
            self.assertLess(abs(area["lat"] * 200 - round(area["lat"] * 200)), 1e-6)

    def test_fast_enough(self):
        start = time.time()
        find_candidate_groups(make_residents(500))
        self.assertLess(time.time() - start, 5)


class EdgeCases(unittest.TestCase):
    def test_weights_add_up_to_100(self):
        self.assertEqual(sum(WEIGHTS.values()), 100)

    def test_handles_no_one(self):
        self.assertEqual(find_candidate_groups([]), [])

    def test_needs_at_least_4(self):
        self.assertEqual(find_candidate_groups([person(i) for i in range(3)]), [])

    def test_one_group_from_4_good_neighbours(self):
        groups = find_candidate_groups([person(i) for i in range(4)])
        self.assertEqual(len(groups), 1)
        g = groups[0]
        self.assertEqual(g["member_ids"], ["t00", "t01", "t02", "t03"])
        self.assertEqual(g["time_slots"], ["sat-afternoon"])
        self.assertEqual(g["activity_tags"], ["books", "coffee"])

    def test_never_bigger_than_6(self):
        groups = find_candidate_groups([person(i) for i in range(13)])
        self.assertTrue(all(len(g["member_ids"]) <= MAX_SIZE for g in groups))
        self.assertEqual(sum(len(g["member_ids"]) for g in groups), 12)

    def test_smaller_max_size(self):
        groups = find_candidate_groups([person(i) for i in range(8)], max_size=4)
        self.assertEqual([len(g["member_ids"]) for g in groups], [4, 4])

    def test_no_group_without_a_shared_time(self):
        slots = ["mon-morning", "tue-morning", "wed-morning", "thu-morning"]
        self.assertEqual(find_candidate_groups([person(i, availability=[s]) for i, s in enumerate(slots)]), [])

    def test_splits_people_when_one_blocked_another(self):
        people = [person(i) for i in range(4)]
        people[0]["blocked"] = ["t03"]
        self.assertEqual(find_candidate_groups(people), [])
        self.assertIsNotNone(group_violation(people))

    def test_block_works_both_ways(self):
        people = [person(i) for i in range(5)]
        people[4]["blocked"] = ["t00"]
        for g in find_candidate_groups(people):
            self.assertFalse("t00" in g["member_ids"] and "t04" in g["member_ids"])

    def test_respects_travel_limits(self):
        near = [person(i) for i in range(4)]
        far = person(9, home={"lat": 40.507, "lon": -74.447}, max_travel_km=0.5)  # about 1.4 km north
        self.assertGreater(distance_km(far["home"], near[0]["home"]), 1)
        self.assertNotIn("t09", find_candidate_groups(near + [far])[0]["member_ids"])

    def test_uses_lowest_budget(self):
        people = [person(i, budget_max=b) for i, b in enumerate([0, 20, 20, 40])]
        self.assertEqual(find_candidate_groups(people)[0]["budget_max"], 0)

    def test_candidate_ids_are_stable(self):
        a = find_candidate_groups([person(i) for i in range(4)])[0]["candidate_id"]
        b = find_candidate_groups([person(i) for i in (3, 2, 1, 0)])[0]["candidate_id"]
        self.assertEqual(a, b)
        self.assertRegex(a, r"^cg_[0-9a-f]{12}$")

    def test_same_fake_residents_every_time(self):
        self.assertEqual(make_residents(10), make_residents(10))
        self.assertNotEqual(make_residents(10), make_residents(10, 8))

    def test_twenty_made_up_residents_give_the_same_groups_every_run(self):
        runs = [find_candidate_groups(make_residents(20)) for _ in range(3)]
        self.assertTrue(runs[0])
        self.assertEqual(runs[0], runs[1])
        self.assertEqual(runs[1], runs[2])


if __name__ == "__main__":
    unittest.main()
