"""Dependency-free tests for DOHMH parsing, dedupe, cuisine mapping and matching (no network)."""
import json
import os
import unittest

from navigation import municipal

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.join(HERE, "fixtures", "dohmh_flatiron_union_sq.json")
PATH = [(40.7411, -73.9897), (40.7359, -73.9911)]


def row(camis, dba, date, grade=None, grade_date=None, lat="40.7400", lng="-73.9900", cuisine="Thai"):
    return {"camis": camis, "dba": dba, "cuisine_description": cuisine, "building": "1",
            "street": "EAST   18 STREET", "boro": "Manhattan", "zipcode": "10003", "latitude": lat,
            "longitude": lng, "inspection_date": date + "T00:00:00.000", "grade": grade,
            "grade_date": grade_date + "T00:00:00.000" if grade_date else None}


class FakeHttp:
    def __init__(self, rows):
        self.rows, self.calls = rows, []

    def get_json(self, url, params=None, headers=None):
        self.calls.append(params)
        return self.rows


class Parse(unittest.TestCase):
    def test_one_record_per_camis_with_latest_letter_grade(self):
        rows = [row("1", "THAI ONE", "2026-03-01", "B", "2026-03-01"),
                row("1", "THAI ONE", "2026-09-14", "A", "2026-09-14"),
                row("1", "THAI ONE", "2026-11-01", "Z")]   # newer, grade pending
        [rec] = municipal.parse_records(rows)
        self.assertEqual((rec["inspection_grade"], rec["inspection_date"]), ("A", "2026-09-14"))
        self.assertEqual(rec["last_inspection_date"], "2026-11-01")
        self.assertEqual(rec["inspection_status"], "graded")
        self.assertEqual(rec["name"], "Thai One")

    def test_statuses_for_missing_grades(self):
        rows = [row("2", "NEW SPOT", "1900-01-01"), row("3", "PENDING", "2026-10-01", "N")]
        recs = {r["camis"]: r for r in municipal.parse_records(rows)}
        self.assertEqual(recs["2"]["inspection_status"], "not_yet_inspected")
        self.assertIsNone(recs["2"]["last_inspection_date"])
        self.assertEqual(recs["3"]["inspection_status"], "no_letter_grade")
        self.assertIsNone(recs["3"]["inspection_grade"])

    def test_rows_without_coordinates_skipped(self):
        self.assertEqual(municipal.parse_records([row("4", "X", "2026-01-01", lat="0", lng="0"),
                                                  row("5", "Y", "2026-01-01", lat=None)]), [])

    def test_display_name_apostrophe(self):
        self.assertEqual(municipal.display_name("JOE'S  PIZZA"), "Joe's Pizza")

    def test_real_fixture_dedupes(self):
        with open(FIXTURE, encoding="utf-8") as f:
            rows = json.load(f)["rows"]
        recs = municipal.parse_records(rows, fetched_at="2026-12-06")
        self.assertEqual(len(recs), len({r["camis"] for r in rows}))
        graded = [r for r in recs if r["inspection_status"] == "graded"]
        self.assertTrue(graded)
        self.assertTrue(all(r["inspection_grade"] in "ABC" and r["inspection_date"] for r in graded))
        self.assertLess(len(municipal.within_corridor(recs, PATH, 50)), len(recs))


class Query(unittest.TestCase):
    def test_corridor_where_has_circles_and_cuisine(self):
        where = municipal.corridor_where(PATH, ["Thai"])
        self.assertEqual(where.count("within_circle"), 4)
        self.assertIn("cuisine_description in ('Thai')", where)

    def test_long_route_capped(self):
        long_path = [(40.70, -74.01), (40.80, -73.95)]   # ~12 km
        self.assertLessEqual(municipal.corridor_where(long_path).count("within_circle"),
                             municipal.MAX_CIRCLES + 1)

    def test_quotes_escaped(self):
        self.assertIn("'Joe''s'", municipal._soql_quote("Joe's"))

    def test_fetch_corridor_filters_by_true_distance(self):
        near = row("1", "NEAR THAI", "2026-01-01", "A", "2026-01-01", lat="40.7385", lng="-73.9904")
        far = row("2", "FAR THAI", "2026-01-01", "A", "2026-01-01", lat="40.7385", lng="-73.9850")
        http = FakeHttp([near, far])
        recs = municipal.fetch_corridor(PATH, "thai", http=http)
        self.assertEqual([r["camis"] for r in recs], ["1"])
        self.assertIn("'Thai'", http.calls[0]["$where"])


class Cache(unittest.TestCase):
    def setUp(self):
        municipal._cache.clear()
        self.addCleanup(municipal._cache.clear)

    def test_live_answers_kept_ten_minutes_failures_not_kept(self):
        from unittest import mock
        from navigation.http import HttpError
        calls, now = [], [0.0]

        class Live:
            def get_json(self, url, params=None, headers=None):
                calls.append(params["$where"])
                if len(calls) == 1:
                    raise HttpError(503, "busy")
                return [row("1", "THAI ONE", "2026-01-01")]

        clock = lambda: now[0]  # noqa: E731
        with mock.patch.object(municipal, "Http", Live):
            with self.assertRaises(HttpError):
                municipal.query_rows("w", clock=clock)
            municipal.query_rows("w", clock=clock)
            municipal.query_rows("w", clock=clock)
            self.assertEqual(len(calls), 2)
            now[0] = municipal.CACHE_SECONDS + 1
            municipal.query_rows("w", clock=clock)
            self.assertEqual(len(calls), 3)


class Near(unittest.TestCase):
    def test_one_query_any_cuisine(self):
        http = FakeHttp([row("1", "THAI VILLA", "2026-05-01", "A", "2026-05-01", cuisine="Asian/Asian Fusion")])
        recs = municipal.fetch_near([(40.74, -73.99), (40.73, -73.98)], http=http)
        self.assertEqual(len(http.calls), 1)
        self.assertEqual(http.calls[0]["$where"].count("within_circle"), 2)
        self.assertNotIn("cuisine_description", http.calls[0]["$where"])
        self.assertEqual(recs[0]["name"], "Thai Villa")

    def test_no_points_no_query(self):
        http = FakeHttp([])
        self.assertEqual(municipal.fetch_near([], http=http), [])
        self.assertEqual(http.calls, [])


class Cuisine(unittest.TestCase):
    def test_aliases_and_fallback(self):
        self.assertEqual(municipal.dohmh_cuisines("Pizza"), ["Pizza"])
        self.assertIn("Japanese", municipal.dohmh_cuisines("sushi"))
        self.assertEqual(municipal.dohmh_cuisines("peruvian"), ["Peruvian"])
        self.assertIsNone(municipal.dohmh_cuisines("vintage clothing"))

    def test_longer_phrases_map_like_the_short_word(self):
        for phrase, word in (("coffee shop", "coffee"), ("local coffee shop", "coffee"), ("Coffee Shops", "coffee"),
                             ("caf\u00e9", "cafe"), ("cafes", "cafe"), ("pizza place", "pizza"),
                             ("italian restaurant", "italian"), ("a good thai restaurant", "thai"),
                             ("mexican food", "mexican"), ("burger joint", "burger"), ("ice cream shop", "ice cream")):
            with self.subTest(phrase):
                self.assertEqual(municipal.dohmh_cuisines(phrase), municipal.dohmh_cuisines(word))
                self.assertTrue(municipal.dohmh_cuisines(phrase))

    def test_plain_restaurant_means_meals(self):
        found = municipal.dohmh_cuisines("local restaurant")
        self.assertIn("Thai", found)
        self.assertNotIn("Coffee/Tea", found)

    def test_shops_that_are_not_food_stay_unmapped(self):
        for phrase in ("local bookstore", "book shop", "gift shop", "art gallery", "american clothing store",
                       "local shop", "barber shop", "a place"):
            with self.subTest(phrase):
                self.assertIsNone(municipal.dohmh_cuisines(phrase))

    def test_food_request(self):
        self.assertTrue(municipal.is_food_request("thai restaurant"))
        self.assertTrue(municipal.is_food_request(cuisine="ramen"))
        self.assertFalse(municipal.is_food_request("local bookstore"))


class Matching(unittest.TestCase):
    RECS = [{"camis": "1", "name": "Joe's Pizza", "lat": 40.7400, "lng": -73.9900},
            {"camis": "2", "name": "Joe's Pizza", "lat": 40.7500, "lng": -73.9800},
            {"camis": "3", "name": "Lucky Thai Kitchen", "lat": 40.7401, "lng": -73.9901}]

    def test_name_and_place_must_both_match(self):
        self.assertEqual(municipal.match_record("Joe's Pizza", 40.7401, -73.9900, self.RECS)["camis"], "1")
        self.assertIsNone(municipal.match_record("Joe's Pizza", 40.7300, -73.9700, self.RECS))
        self.assertIsNone(municipal.match_record("Totally Different", 40.7400, -73.9900, self.RECS))

    def test_accents_ignored(self):
        recs = [{"camis": "4", "name": "Devocion", "lat": 40.7400, "lng": -73.9900}]
        self.assertEqual(municipal.match_record("Devoción", 40.7400, -73.9900, recs)["camis"], "4")

    def test_shared_number_alone_is_not_a_match(self):
        recs = [{"camis": "5", "name": ":3 Coffee", "lat": 40.7401, "lng": -73.9909}]
        self.assertIsNone(municipal.match_record("Thai Mis Delicias (truck.3)", 40.7401, -73.9909, recs))
        self.assertEqual(municipal.match_record("3 Coffee", 40.7401, -73.9909, recs)["camis"], "5")

    def test_generic_words_ignored(self):
        self.assertEqual(municipal.match_record("Lucky Thai", 40.7401, -73.9901, self.RECS)["camis"], "3")

    def test_lookup_outside_nyc(self):
        out = municipal.lookup("Anything", 42.36, -71.06, http=FakeHttp([]))
        self.assertEqual(out["inspection_status"], "not_applicable")
        self.assertFalse(out["municipal_data_available"])

    def test_lookup_no_record_is_not_a_verdict(self):
        out = municipal.lookup("Nowhere Cafe", 40.74, -73.99, http=FakeHttp([]))
        self.assertEqual(out["inspection_status"], "no_record")
        self.assertIn("not proof", out["reason"])

    def test_lookup_by_name_only_is_exact_and_flags_duplicates(self):
        http = FakeHttp([row("7", "JOE'S PIZZA", "2026-01-01", "A", "2026-01-01"),
                         row("8", "JOE'S PIZZA", "2026-02-01", "A", "2026-02-01", lat="40.75")])
        out = municipal.lookup("Joe's  pizza", http=http)
        self.assertEqual(http.calls[0]["$where"], "dba = 'JOE''S PIZZA'")
        self.assertFalse(out["municipal_data_available"])
        self.assertIn("2 DOHMH records", out["reason"])

    def test_lookup_found(self):
        http = FakeHttp([row("9", "LUCKY THAI", "2026-09-14", "A", "2026-09-14", lat="40.7400", lng="-73.9900")])
        out = municipal.lookup("Lucky Thai", 40.7400, -73.9900, http=http)
        self.assertTrue(out["municipal_data_available"])
        self.assertEqual((out["inspection_grade"], out["inspection_date"]), ("A", "2026-09-14"))


if __name__ == "__main__":
    unittest.main()
