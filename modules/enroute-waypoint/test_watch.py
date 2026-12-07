"""Step-free trips that react to elevator reports, on saved MTA data. No keys, no network."""
import io
import random
import unittest
import zipfile
from datetime import date, datetime, timedelta

from backend import elevator_demo, mta, sandbox, timetable
from backend.watch import BadPlace, Watch

JAY_TO_KINGS = {"origin": "Jay St-MetroTech", "destination": "Kings Hwy (F)", "step_free": True}


def no_sandbox(report, inputs):
    raise sandbox.SandboxUnavailable(sandbox.NO_KEY)


class Saved(unittest.TestCase):
    def setUp(self):
        self.data, self.sent = mta.MtaData(use_saved=True), []
        self.watch = Watch(data=self.data, publish=lambda t, p: self.sent.append((t, p)), run_check=no_sandbox)
        self.day = self.watch.clock().date()
        self.home_by = f"{self.day + timedelta(days=1)}T00:30:00-05:00"

    def save(self, **changes):
        return self.watch.watch_trip({**JAY_TO_KINGS, "arrive_by": self.home_by, **changes})["answer"]

    def verified(self, equipment_id="EL708"):
        for rider in ("a", "b"):
            done = self.watch.report_elevator(equipment_id, reporter=rider)
        self.assertEqual(done["verification"]["result"], "verified")
        return done

    def blocked_stops(self, *equipment_ids):
        rules = timetable.StepFree(self.watch._stations(), self.data.elevators(),
                                   [(e, 0, float("inf")) for e in equipment_ids])
        return set(rules.blocked)


class Replan(Saved):
    def test_a_verified_report_moves_the_departure_and_no_route_uses_that_elevator(self):
        before = self.save()
        done = self.verified()
        trip = self.watch.view(before["trip_id"])
        self.assertEqual((trip["state"], trip["start"], trip["version"]), ("at_risk", before["start"], 1))
        self.assertLess(trip["replan"]["start"], before["start"])
        self.assertLessEqual(trip["replan"]["end"], self.home_by)
        stops = {x[k][:-1] for x in trip["replan"]["legs"] for k in ("from_stop", "to_stop")}
        self.assertFalse(stops & self.blocked_stops("EL708"))
        (topic, event), = self.sent
        self.assertEqual(topic, "route.affected")
        self.assertEqual({k: event[k] for k in ("trip_id", "severity", "cause", "report_id", "verification_id")},
                         {"trip_id": trip["trip_id"], "severity": "high", "cause": "report",
                          "report_id": done["report"]["report_id"],
                          "verification_id": done["verification"]["verification_id"]})

    def test_the_trip_changes_only_when_the_person_accepts(self):
        trip = self.save()
        self.verified()
        plan = self.watch.view(trip["trip_id"])["replan"]
        with self.assertRaises(KeyError):
            self.watch.decide(trip["trip_id"], "plan-other", True)
        self.assertEqual(self.watch.view(trip["trip_id"])["start"], trip["start"])
        after = self.watch.decide(trip["trip_id"], plan["proposal_id"], True)
        self.assertEqual((after["start"], after["version"], after["replan"]), (plan["start"], 2, None))
        with self.assertRaises(KeyError):
            self.watch.decide(trip["trip_id"], plan["proposal_id"], True)

    def test_a_refused_plan_is_not_offered_again(self):
        trip = self.save()
        self.verified()
        self.watch.decide(trip["trip_id"], self.watch.view(trip["trip_id"])["replan"]["proposal_id"], False)
        self.watch.recheck()
        self.assertIsNone(self.watch.view(trip["trip_id"])["replan"])
        self.assertEqual(len(self.sent), 1)

    def test_an_expired_report_is_no_longer_avoided(self):
        trip, done = self.save(), self.verified()
        event = {"report_id": done["report"]["report_id"], "kind": "elevator_out"}
        self.watch.on_report_expired(event)
        self.watch.on_report_expired(event)
        after = self.watch.view(trip["trip_id"])
        self.assertEqual((after["state"], after["replan"]), ("on_track", None))

    def test_reports_expire_by_the_clock(self):
        trip = self.save()
        self.verified()
        start = self.watch.clock()
        self.watch.clock = self.watch.reports.clock = lambda: start + timedelta(hours=4, minutes=1)
        self.watch.expire_reports()
        self.assertEqual(self.watch.avoided, {})
        self.assertEqual(self.watch.view(trip["trip_id"])["state"], "on_track")

    def test_one_rider_changes_nothing(self):
        trip = self.save()
        for _ in range(5):
            self.watch.report_elevator("EL708", reporter="same person")
        self.assertEqual(self.watch.view(trip["trip_id"])["state"], "on_track")
        self.assertEqual(self.sent, [])

    def test_trips_that_do_not_need_elevators_are_left_alone(self):
        trip = self.save(step_free=False)
        self.verified()
        self.assertFalse(self.watch.route_affected(trip)["answer"]["affected"])
        self.assertIsNone(self.watch.view(trip["trip_id"])["replan"])

    def test_host_events_are_checked_and_safe_to_repeat(self):
        trip = self.save()
        good = {"report_id": "r1", "kind": "elevator_out", "verification_id": "v1",
                "subject_key": {"type": "station_equipment_id", "value": "EL708"}, "official_status": "disagrees"}
        for bad in ({}, {**good, "kind": "no_heat"}, {**good, "verification_id": None},
                    {**good, "subject_key": {"type": "bin", "value": "EL708"}},
                    {**good, "subject_key": {"type": "station_equipment_id", "value": "EL0"}}):
            self.watch.on_report_verified(bad)
        self.assertEqual((self.watch.avoided, self.sent), ({}, []))
        self.watch.on_report_verified(good)
        self.watch.on_report_verified(good)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0][1]["trip_id"], trip["trip_id"])

    def test_an_outage_the_mta_adds_is_a_city_change(self):
        trip = self.save()
        feed = self.data.get("outages")
        row = {"equipment": "EL708", "isupcomingoutage": "N", "outagedate": "12/07/2026 02:00:00 PM",
               "estimatedreturntoservice": "12/09/2026 02:00:00 PM"}
        real = self.data.get
        self.data.get = lambda name: {**feed, "rows": [*feed["rows"], row]} if name == "outages" else real(name)
        self.watch.recheck()
        self.assertEqual(self.sent[0][1]["cause"], "city_change")
        self.assertTrue(self.sent[0][1]["change_id"].startswith("nyct_ene:EL708:"))
        self.assertEqual(self.watch.view(trip["trip_id"])["state"], "at_risk")

    def test_the_demo_runs(self):
        lines = []
        elevator_demo.run(lines.append)
        self.assertIn("official status disagrees", "\n".join(lines))


class LatestDeparture(Saved):
    def test_without_the_outage_feed_step_free_is_unknown(self):
        trip = self.save()
        real = self.data.get
        now = self.watch.clock()
        self.watch.clock = lambda: now
        self.data.get = lambda name: None if name == "outages" else real(name)
        reply = self.watch.latest_departure("Jay St-MetroTech", "Kings Hwy (F)", arrive_by=self.home_by, step_free=True)
        self.assertEqual((reply["answer"], reply["status"]), ("UNKNOWN", "stale"))
        self.assertEqual(self.watch.route_affected(trip)["answer"], "UNKNOWN")
        plain = self.watch.latest_departure("Jay St-MetroTech", "Kings Hwy (F)", arrive_by=self.home_by)
        self.assertNotEqual(plain["answer"], "UNKNOWN")

    def test_wording_and_evidence(self):
        reply = self.watch.latest_departure("Jay St-MetroTech", "Kings Hwy (F)", arrive_by=self.home_by, step_free=True)
        self.assertEqual(reply["answer"]["label"], "candidate step-free route")
        self.assertEqual(len(reply["evidence"]), len(reply["answer"]["legs"]))
        self.assertNotIn("safe", reply["reason"].lower())

    def test_places(self):
        for bad in ("Church Av", "Nowhere", "", {"station_id": "nope"}, {"lat": 0, "lon": 0}, {}, None):
            with self.assertRaises(BadPlace, msg=repr(bad)):
                self.watch.latest_departure(bad, "Kings Hwy (F)", arrive_by=self.home_by)
        near = self.watch.latest_departure({"lat": 40.6923, "lon": -73.9872}, {"station_id": "F35"}, arrive_by=self.home_by)
        self.assertLess(near["answer"]["leave_at"], near["answer"]["legs"][0]["depart"])

    def test_a_day_the_saved_timetable_lacks_is_unknown(self):
        reply = self.watch.latest_departure("Jay St-MetroTech", "Kings Hwy (F)", arrive_by="2026-12-20T23:00:00")
        self.assertEqual(reply["answer"], "UNKNOWN")
        with self.assertRaises(ValueError):
            self.watch.latest_departure("Jay St-MetroTech", "Kings Hwy (F)", arrive_by="tonight")

    def test_an_outage_blocks_night_trains_on_the_same_platform(self):
        # EL709 serves "R", but at night the N stops at the same Jay St platform.
        self.assertEqual(self.blocked_stops("EL709"), {"R29"})
        self.assertEqual(self.blocked_stops("EL706"), {"R29", "A41"})  # the street elevator
        # Its lines ("LIRR") are not subway lines, so the whole station is blocked.
        self.assertTrue(self.blocked_stops("EL418X"))

    def test_planned_work_counts_only_during_its_hours(self):
        ten, six = 22 * 3600, 30 * 3600
        rules = timetable.StepFree(self.watch._stations(), self.data.elevators(), [("EL708", ten, six)])
        self.assertTrue(rules.allows("A41S", ten - 1))
        self.assertFalse(rules.allows("A41S", ten + 1))
        self.assertTrue(rules.allows("A41S", six + 1))


class SmallStations:
    """Stations named by one letter; platforms are the letter plus N or S."""
    complex = name = staticmethod(lambda platform: platform[:1])


class Search(unittest.TestCase):
    def brute_force(self, trips, limit, allowed):
        """Latest departure from A to D by trying every journey of up to four trains."""
        best = None

        def ride(station, ready, left, first):
            nonlocal best
            for calls in trips:
                for i, (stop, _, dep) in enumerate(calls):
                    if stop[0] != station or stop not in allowed or (first is not None and dep < ready):
                        continue
                    for off, arr, _ in calls[i + 1:]:
                        if off not in allowed or arr > limit:
                            continue
                        start = dep if first is None else first
                        if off[0] == "D":
                            best = start if best is None else max(best, start)
                        elif left > 1:
                            ride(off[0], arr + timetable.DEFAULT_CHANGE_SECONDS, left - 1, start)
        ride("A", 0, 4, None)
        return best

    def test_matches_trying_every_journey(self):
        rng, start = random.Random(7), datetime(2026, 12, 7, 18, tzinfo=mta.NYC)
        found_some = 0
        for _ in range(150):
            trips = []
            for _ in range(rng.randint(2, 7)):
                t, calls, side = rng.randrange(0, 5000), [], rng.choice("NS")
                for letter in rng.sample("ABCDE", rng.randint(2, 4)):
                    calls.append([letter + side, t, t + 30])
                    t += rng.randrange(120, 900)
                trips.append(calls)
            allowed = {x + s for x in "ABCDE" for s in "NS" if rng.random() < 0.85}
            limit = rng.randrange(3000, 8000)
            got = timetable.latest([(start, {"trips": [["Q", c] for c in trips], "changes": []})], SmallStations,
                                   {"A": 0}, {"D": 0}, start + timedelta(seconds=limit), lambda p, when: p in allowed)
            want = self.brute_force(trips, limit, allowed)
            leave = None if got is None else datetime.fromisoformat(got["leave_at"]).timestamp() - start.timestamp()
            self.assertEqual(leave, want)
            found_some += want is not None
        self.assertGreater(found_some, 30)

    def test_service_day_reads_the_calendar_and_its_exceptions(self):
        files = {
            "feed_info.txt": "feed_start_date,feed_end_date\n20261201,20261231\n",
            "calendar.txt": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
                            "W,1,1,1,1,1,0,0,20261201,20261231\n",
            "calendar_dates.txt": "service_id,date,exception_type\nW,20261208,2\nX,20261208,1\n",
            "trips.txt": "route_id,trip_id,service_id\nF,t1,W\nG,t2,X\n",
            "stop_times.txt": "trip_id,stop_id,arrival_time,departure_time,stop_sequence\n"
                              "t1,BN,24:05:00,24:05:30,2\nt1,AN,23:59:00,24:00:00,1\nt2,AN,10:00:00,10:00:00,1\n",
            "transfers.txt": "from_stop_id,to_stop_id,transfer_type,min_transfer_time\nA,A,2,180\n",
        }
        blob = io.BytesIO()
        with zipfile.ZipFile(blob, "w") as z:
            for name, text in files.items():
                z.writestr(name, text)
        with zipfile.ZipFile(blob) as z:
            self.assertEqual(timetable.service_day(z, date(2026, 12, 7))["trips"],
                             [["F", [["AN", 86340, 86400], ["BN", 86700, 86730]]]])
            self.assertEqual([t[0] for t in timetable.service_day(z, date(2026, 12, 8))["trips"]], ["G"])
            with self.assertRaises(timetable.TimetableUnavailable):
                timetable.service_day(z, date(2027, 2, 1))


if __name__ == "__main__":
    unittest.main()
