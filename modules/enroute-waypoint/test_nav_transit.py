"""plan_route on saved MTA data and hand-made Transitous answers. No keys, no network."""
import json
import os
import unittest
from datetime import timedelta
from unittest import mock

from backend import mta
from backend.watch import BadPlace, Watch
from navigation import transit
from navigation.http import HttpError

SUB = transit.SUBWAY_PREFIX
UNION_SQ, CROWN_HTS = {"lat": 40.7357, "lng": -73.9905}, {"lat": 40.6782, "lng": -73.9442}


def place(name, stop=None):
    return {"name": name, "lat": 40.7, "lon": -73.9, **({"stopId": stop} if stop else {})}


def leg(mode, frm, to, start, end, route=None, **extra):
    return {"mode": mode, "from": frm, "to": to, "startTime": start, "endTime": end, "routeShortName": route,
            "realTime": False, **extra}


def subway(route, a, a_name, b, b_name, start, end, **extra):
    return leg("SUBWAY", place(a_name, SUB + a), place(b_name, SUB + b), start, end, route, headsign="x", **extra)


def trip(*legs, transfers=0):
    return {"startTime": legs[0]["startTime"], "endTime": legs[-1]["endTime"], "transfers": transfers,
            "duration": 1200, "legs": list(legs)}


# Times are UTC, as Transitous sends them: 19:05Z is 14:05 in New York in December.
STEP_FREE_OK = trip(leg("WALK", place("START"), place("14 St-Union Sq", SUB + "R20S"), "2026-12-08T19:02:00Z",
                        "2026-12-08T19:05:00Z", distance=120.0),
                    subway("R", "R20S", "14 St-Union Sq", "R30S", "DeKalb Av", "2026-12-08T19:05:00Z",
                           "2026-12-08T19:20:00Z"),
                    leg("WALK", place("DeKalb Av", SUB + "R30S"), place("END"), "2026-12-08T19:20:00Z",
                        "2026-12-08T19:25:00Z"))
NOT_ACCESSIBLE = trip(subway("R", "R19S", "23 St", "R24S", "City Hall", "2026-12-08T19:03:00Z",
                             "2026-12-08T19:14:00Z"))
WITH_BUS = trip(subway("R", "R20S", "14 St-Union Sq", "R30S", "DeKalb Av", "2026-12-08T19:10:00Z",
                       "2026-12-08T19:25:00Z"),
                leg("BUS", place("FULTON ST", "us-ny-MTA-BusBrooklyn_1"), place("ATLANTIC AV", "us-ny-MTA-BusBrooklyn_2"),
                    "2026-12-08T19:30:00Z", "2026-12-08T19:40:00Z", "B43", wheelchairAccessible="NOT_ACCESSIBLE"),
                transfers=1)
WALK_ONLY = trip(leg("WALK", place("START"), place("END"), "2026-12-08T19:00:00Z", "2026-12-08T19:09:00Z",
                     distance=650.0))
ANSWER = {"itineraries": [STEP_FREE_OK, NOT_ACCESSIBLE, WITH_BUS], "direct": [WALK_ONLY]}
AT = "2026-12-08T14:00:00-05:00"


class FakeHttp:
    def __init__(self, answer=None, error=None):
        self.answer, self.error, self.calls = answer, error, []

    def get_json(self, url, params=None, headers=None):
        self.calls.append((url, params, headers))
        if self.error:
            raise self.error
        return json.loads(json.dumps(self.answer))


class Base(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.dict(os.environ, {"NAV_MODE": ""})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.watch = Watch(data=mta.MtaData(use_saved=True), publish=lambda *a: None)

    def plan(self, answer=ANSWER, **kw):
        self.http = FakeHttp(kw.pop("answer_override", answer), kw.pop("error", None))
        return transit.plan_route(kw.pop("origin", UNION_SQ), kw.pop("dest", CROWN_HTS), kw.pop("at", AT),
                                  watch=self.watch, http=self.http, **kw)


class Request(Base):
    def test_only_transitous_is_asked_and_step_free_asks_for_wheelchair_paths(self):
        self.plan(step_free=True, arrive_by=True)
        [(url, params, headers)] = self.http.calls
        self.assertEqual(url, transit.TRANSITOUS_URL)
        self.assertNotIn("google", url)
        self.assertEqual((params["pedestrianProfile"], params["arriveBy"]), ("WHEELCHAIR", "true"))
        self.assertNotIn("transitModes", params)  # Transitous answers nothing with SUBWAY
        self.assertEqual(params["time"], "2026-12-08T14:00:00-05:00")
        self.assertTrue(headers["User-Agent"].startswith("nyc-waypoint/"))

    def test_contact_goes_in_user_agent_only_when_set(self):
        with mock.patch.dict(os.environ, {"TRANSITOUS_CONTACT": "https://example.org/team"}):
            self.plan()
        self.assertIn("https://example.org/team", self.http.calls[0][2]["User-Agent"])

    def test_offline_mode_never_calls_transitous(self):
        with mock.patch.dict(os.environ, {"NAV_MODE": "offline"}):
            reply = self.plan()
        self.assertEqual(self.http.calls, [])
        self.assertEqual(reply["answer"], "UNKNOWN")
        self.assertIn("offline", reply["reason"])


class Standard(Base):
    def test_options_are_candidates_with_freshness_and_attribution(self):
        reply = self.plan()
        self.assertEqual(reply["status"], "ok")
        answer = reply["answer"]
        self.assertEqual(len(answer["options"]), transit.MAX_OPTIONS)
        for option in answer["options"]:
            self.assertEqual(option["label"], "candidate route")
            self.assertIn("Transitous", option["freshness"])
            self.assertTrue(option["depart"].endswith("-05:00"))
        self.assertEqual(answer["options"][0]["legs"][0]["mode"], "walk")   # earliest arrival first
        self.assertIn("transitous.org/sources", answer["attribution"])
        self.assertNotIn("safe", json.dumps(reply).lower())
        self.assertTrue(reply["evidence"])
        self.assertEqual({e["source"] for e in reply["evidence"]}, {"transitous"})

    def test_subway_legs_carry_mta_platforms(self):
        option = self.plan(answer_override={"itineraries": [STEP_FREE_OK]})["answer"]["options"][0]
        ride = option["legs"][1]
        self.assertEqual((ride["from_stop"], ride["to_stop"], ride["route"]), ("R20S", "R30S", "R"))
        self.assertEqual((ride["depart"], option["legs"][0]["from"]), ("2026-12-08T14:05:00-05:00", "Start"))

    def test_cancelled_trip_dropped(self):
        cancelled = trip(subway("R", "R20S", "14 St-Union Sq", "R30S", "DeKalb Av", "2026-12-08T19:05:00Z",
                                "2026-12-08T19:20:00Z", cancelled=True))
        reply = self.plan(answer_override={"itineraries": [cancelled]})
        self.assertEqual(reply["answer"], "UNKNOWN")

    def test_transitous_down_without_arrive_by_is_unknown(self):
        reply = self.plan(error=HttpError(503, "busy"))
        self.assertEqual((reply["answer"], reply["status"]), ("UNKNOWN", "unknown"))
        self.assertIn("could not be reached", reply["reason"])


class StepFree(Base):
    def test_only_checked_subway_options_are_kept(self):
        reply = self.plan(step_free=True)
        answer = reply["answer"]
        [option] = [o for o in answer["options"] if any(leg["mode"] == "subway" for leg in o["legs"])]
        self.assertEqual(option["label"], "candidate step-free route")
        self.assertIn("elevator outages as of", option["freshness"])
        self.assertEqual({x["status"] for x in answer["left_out"]}, {"blocked", "unknown"})
        why = " ".join(w for x in answer["left_out"] for w in x["why"])
        self.assertIn("23 St (R) is not listed as accessible", why)
        self.assertIn("B43 bus", why)
        kinds = {e["kind"] for e in reply["evidence"]}
        self.assertTrue({"scheduled_trip", "station_accessible", "elevator_outages_checked"} <= kinds)
        self.assertIn("check the signs", reply["reason"])

    def test_wheelchair_and_stroller_mean_step_free(self):
        for profile in ("wheelchair", "stroller"):
            with self.subTest(profile):
                answer = self.plan(profile=profile)["answer"]
                self.assertTrue(answer["step_free"])
                self.assertTrue(answer["left_out"])

    def test_banned_elevator_blocks_the_platform(self):
        reply = self.plan(answer_override={"itineraries": [STEP_FREE_OK]}, step_free=True, ban=["EL370"])
        self.assertEqual((reply["answer"], reply["status"]), ("UNKNOWN", "unknown"))
        self.assertIn("EL370", reply["reason"])
        self.assertIn("does not mean there is no way", reply["reason"])

    def test_listed_outage_counts_only_while_it_lasts(self):
        # Saved feed: EL220 (14 St-Union Sq, N/Q/R/W) is planned out 2027-01-18 22:00 to 2027-01-19 06:00.
        def at(hour_utc):
            moved = json.loads(json.dumps(STEP_FREE_OK))
            for item in [moved, *moved["legs"]]:
                for key in ("startTime", "endTime"):
                    item[key] = item[key].replace("2026-12-08T19", f"2027-01-{hour_utc}")
            return {"itineraries": [moved]}
        during = self.plan(answer_override=at("19T04"), step_free=True, at="2027-01-18T23:00:00-05:00")
        self.assertEqual(during["answer"], "UNKNOWN")
        self.assertIn("EL220", during["reason"])
        before = self.plan(answer_override=at("19T00"), step_free=True, at="2027-01-18T19:00:00-05:00")
        self.assertEqual(len(before["answer"]["options"]), 1)

    def test_no_outage_feed_means_no_step_free_answer(self):
        with mock.patch.object(self.watch.data, "outage_times", return_value=(None, None)):
            reply = self.plan(step_free=True)
        self.assertEqual((reply["answer"], reply["status"]), ("UNKNOWN", "stale"))
        self.assertEqual(self.http.calls, [])

    def test_chosen_option_can_be_checked_by_route_affected(self):
        option = self.plan(answer_override={"itineraries": [STEP_FREE_OK]}, step_free=True)["answer"]["options"][0]
        checked = self.watch.route_affected({"legs": option["legs"], "step_free": True})
        self.assertFalse(checked["answer"]["affected"])

    def test_transitous_down_arrive_by_falls_back_to_the_mta_timetable(self):
        home_by = f"{self.watch.clock().date() + timedelta(days=1)}T00:30:00-05:00"
        reply = self.plan(error=HttpError(0, "timed out"), origin="Jay St-MetroTech", dest="Kings Hwy (F)",
                          at=home_by, arrive_by=True, step_free=True)
        [option] = reply["answer"]["options"]
        self.assertEqual((option["source"], option["label"]), ("mta-timetable", "candidate step-free route"))
        self.assertIn("estimated", option["freshness"])
        self.assertIn("could not be reached", reply["reason"])


class Inputs(Base):
    def test_ebike_is_unknown_without_a_call(self):
        reply = self.plan(profile="ebike")
        self.assertEqual(reply["answer"], "UNKNOWN")
        self.assertEqual(self.http.calls, [])

    def test_bad_profile_and_places(self):
        with self.assertRaises(ValueError):
            self.plan(profile="jetpack")
        with self.assertRaises(BadPlace):
            self.plan(origin={"lat": "north"})
        with self.assertRaises(BadPlace):
            self.plan(origin="No Such Station Anywhere")
        with self.assertRaises(BadPlace) as caught:
            self.plan(origin="14 St")   # several stations share the name
        self.assertIn("Say which", str(caught.exception))

    def test_station_names_and_ids_become_coordinates(self):
        self.plan(origin="Jay St-MetroTech", dest={"station_id": "R30"})
        params = self.http.calls[0][1]
        self.assertTrue(params["fromPlace"].startswith("40.69"))
        self.assertTrue(params["toPlace"].startswith("40.69"))


if __name__ == "__main__":
    unittest.main()
