# Elevator reports and step-free trips

Code: `backend/elevator_check.py` (the check), `mta.py` (data), `timetable.py` (trains), `watch.py` (trips and events), `reports.py` (stand-in store), `intake.py`, `sandbox.py`.

## The check

`verify_elevator_out(report, inputs)` returns a Verification. Our answers to the spec's open questions:

| Evidence | Result | `official_status` |
|---|---|---|
| The MTA lists the outage at the time seen | `verified` | `agrees` |
| 3 separate riders within 2 hours | `verified` | `disagrees`, or `silent` with no fresh feed |
| 2 separate riders, and unexpected breakdowns in 4 of the last 6 months | `verified` | same |
| 2 or more riders say it is not out, and nobody else backs the report | `contradicted` | same |
| Anything else, including one rider against the feed | `unverifiable` | same |

- Each rider who disagrees cancels one who agrees. The same person or the same photo counts once.
- The MTA feed alone never contradicts a rider. An elevator missing from the feed is "no outage listed", never "working".
- A report counts for 4 hours. A feed copy counts for 15 minutes.

The 36 labelled cases are in `fixtures/elevator_cases.json`: real MTA outages, rows and history, with made-up riders. Ten are attacks (one person reporting five times, instructions inside the claim). After changing the rules or cases:

```bash
python3 -m backend.elevator_score --write
```

`python3 -m backend.mta_fixtures` downloads new MTA copies. The cases use minutes from the saved feed and name real outages, so they need updating too.

## Trips

- A person who can't use stairs may board, change or leave only at platforms the MTA lists as accessible and where no elevator for those lines is out. An outage blocks both directions and every train at that platform, because the elevator list has no direction data and night trains use daytime platforms.
- Planned work counts only during its hours. A current outage counts until its estimated return, and longer if it is still listed.
- Without a current outage feed, step-free answers are `UNKNOWN`.
- A verified report applies to trips in the next 12 hours, until `report.expired`.
- When a saved trip is hit, we publish `route.affected` once and store a proposed plan. The trip changes only through `/transit-trips/{id}/confirm`.
- The timetable is the MTA's supplemented file (about 20 MB), downloaded on first use and kept for 6 hours in the system's temporary folder. Set `MTA_TIMETABLE_ZIP` to keep it elsewhere.

`NAV_MODE=offline` uses the saved copies and replays the moment they were saved (7 December 2026, 14:23).

## Sandbox

With `E2B_API_KEY` set, the check runs in a fresh E2B sandbox: internet off, no keys inside, 60-second limit, destroyed after, one log line each. Only fixed code from this repository runs there, never code a model wrote. Without a key the same check runs on our server and the reply says so. Intake photos are opened only in a sandbox, so without a key they are not read.
