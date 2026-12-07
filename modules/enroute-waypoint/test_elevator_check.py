"""verify_elevator_out on the labelled cases. No keys, no network."""
import ast
import json
import unittest
from pathlib import Path

from backend import elevator_check, elevator_score, mta
from backend.elevator_check import verify_elevator_out

CASES = elevator_score.load_cases()
FIELDS = {"verification_id", "report_id", "check_id", "sources", "result", "official_status", "score",
          "explanation", "sandbox_run_id", "ran_at"}


class LabelledCases(unittest.TestCase):
    def test_every_case_gets_its_expected_state(self):
        for case in CASES:
            with self.subTest(case["id"]):
                found = verify_elevator_out(*elevator_score.build(case))
                self.assertEqual((found["result"], found["official_status"]), (case["expect"], case["official_status"]),
                                 found["explanation"])
                self.assertEqual(set(found), FIELDS)

    def test_there_are_enough_cases_of_each_label(self):
        labels = [c["label"] for c in CASES]
        self.assertGreaterEqual(min(labels.count(x) for x in ("true", "false", "uncertain")), 3)
        self.assertGreaterEqual(len(CASES), 10)
        self.assertGreaterEqual(sum(bool(c.get("poisoned")) for c in CASES), 10)
        expected = {"true": "verified", "false": "contradicted", "uncertain": "unverifiable"}
        self.assertTrue(all(c["expect"] == expected[c["label"]] for c in CASES))

    def test_the_published_score_is_what_the_check_scores_now(self):
        found = elevator_score.score(CASES)
        self.assertEqual(found, json.loads(elevator_score.SCORE.read_text()))
        self.assertGreaterEqual(found["published"]["replay_precision"], 0.9)

    def test_the_score_notices_a_check_that_believes_everyone(self):
        def gullible(report, inputs):
            return {"result": "verified"}
        self.assertLess(elevator_score.score(CASES, gullible)["published"]["replay_precision"], 0.5)


class Rules(unittest.TestCase):
    def test_the_mta_feed_alone_never_contradicts_a_rider_or_says_working(self):
        data = mta.MtaData(use_saved=True)
        for equipment_id in list(data.elevators())[::20]:
            report, inputs = elevator_score.build({"id": "x", "elevator": equipment_id, "seen": 0}, data)
            found = verify_elevator_out(report, inputs)
            self.assertNotEqual(found["result"], "contradicted")
            self.assertNotIn("working", found["explanation"])

    def test_bad_input_is_unverifiable_never_an_error(self):
        report, inputs = elevator_score.build(CASES[8])
        junk = [None, [], "x", 5, {}, {"type": 1}]
        for value in junk:
            self.assertEqual(verify_elevator_out(value, value)["result"], "unverifiable")
            for key in report:
                self.assertIn(verify_elevator_out({**report, key: value}, inputs)["result"], ("verified", "unverifiable"))
            for key in inputs:
                verify_elevator_out(report, {**inputs, key: value})

    def test_history_after_the_report_is_not_used(self):
        report, inputs = elevator_score.build(next(c for c in CASES if c["id"] == "two-riders-bad-history"))
        for row in inputs["history"]:
            row["month"] = "2027-" + row["month"][5:]
        self.assertEqual(verify_elevator_out(report, inputs)["result"], "unverifiable")

    def test_the_file_sent_to_the_sandbox_needs_only_the_standard_library(self):
        tree = ast.parse(Path(elevator_check.__file__).read_text())
        imports = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | \
                  {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertEqual(imports, {"hashlib", "json", "datetime"})


class Feed(unittest.TestCase):
    def test_a_dead_or_empty_outage_feed_is_missing_not_old(self):
        def down(url):
            raise OSError("no network")
        for fetch in (down, lambda url: b"[]", lambda url: b"<html>", lambda url: b"{}"):
            data = mta.MtaData(use_saved=False, fetch=fetch)
            self.assertIsNone(data.get("outages"))
            self.assertTrue(data.get("equipment")["rows"])  # the slow lists fall back to the saved copy
            self.assertEqual(data.check_inputs("EL708", mta.now_nyc())["snapshots"], [])

    def test_a_feed_copy_is_reused_for_a_minute(self):
        calls, clock = [], [0]
        data = mta.MtaData(use_saved=False, fetch=lambda url: calls.append(url) or b'[{"equipment":"EL1"}]',
                           clock=lambda: clock[0])
        for clock[0] in (0, 59, 61):
            data.get("outages")
        self.assertEqual(len(calls), 2)

    def test_station_names_match_however_they_are_written(self):
        data = mta.MtaData(use_saved=True)
        ids = [{r["equipmentno"] for r in data.find_elevators(n)} for n in
               ("Jay St-MetroTech", "jay street metro tech", "Jay St")]
        self.assertTrue(ids[0] and ids[0] == ids[1] == ids[2])
        self.assertEqual(data.find_elevators("Nowhere Plaza"), [])


if __name__ == "__main__":
    unittest.main()
