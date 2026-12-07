"""The elevator story on saved MTA data, with no keys and no internet:  python3 -m backend.elevator_demo"""
from datetime import timedelta

from . import mta
from .watch import Watch

ELEVATOR = "EL708"  # Jay St-MetroTech, to the Coney Island-bound F platform
TRIP = {"origin": "Jay St-MetroTech", "destination": "Kings Hwy (F)", "step_free": True}


def run(say=print):
    watch = Watch(data=mta.MtaData(use_saved=True), publish=lambda topic, payload: None)
    now = watch.clock()
    say(f"Replay of MTA data saved {now:%Y-%m-%d}. The riders are made up.\n")
    trip = watch.watch_trip({**TRIP, "arrive_by": f"{(now + timedelta(days=1)):%Y-%m-%d}T00:30:00"})["answer"]

    def show(t):
        rides = ", then ".join(f"{x['route']} from {x['from']} at {x['depart'][11:16]} to {x['to']}" for x in t["legs"])
        return f"leave by {t['start'][11:16]}, arrive {t['end'][11:16]}: {rides}"
    say(f"1. Dana can't use stairs and must be home by 00:30. Plan 1: {show(trip)}.")
    row = next(e for e in watch.elevator_status("Jay St-MetroTech")["answer"] if e["equipment_id"] == ELEVATOR)
    say(f"2. MTA feed for {ELEVATOR}: {row['mta']}.")
    first = watch.report_elevator(ELEVATOR, reporter="rider-1", channel="replay", origin="replayed",
                                  observed_at=now - timedelta(minutes=5))
    say(f"3. One rider reports it out: {first['verification']['result']}. {first['verification']['explanation']}")
    second = watch.report_elevator(ELEVATOR, reporter="rider-2")
    check = second["verification"]
    say(f"4. A second rider reports it: {check['result']}, official status {check['official_status']}. {check['explanation']}")
    say(f"   {second['sandbox']['note']}")
    trip = watch.view(trip["trip_id"])
    say(f"5. Dana's trip is {trip['state'].replace('_', ' ')}. Proposed plan 2 ({trip['replan']['label']}): {show(trip['replan'])}.")
    say(f"   Until Dana accepts, plan 1 stays: leave by {trip['start'][11:16]}.")
    trip = watch.decide(trip["trip_id"], trip["replan"]["proposal_id"], True)
    say(f"6. Dana accepts. Plan {trip['version']}: leave by {trip['start'][11:16]}.")
    watch.on_report_expired({"report_id": second["report"]["report_id"]})
    back = watch.view(trip["trip_id"])["replan"]
    say(f"7. The report expires, so the later train is offered again: leave by {back['start'][11:16]}.")
    return watch


if __name__ == "__main__":
    run()
