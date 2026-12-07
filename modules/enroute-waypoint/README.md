# enroute-waypoint (NYC Waypoint)

Finds independent local businesses along a walking route, and helps subway riders who can't use stairs when an elevator goes out. Team enRoute; spec: [specs/enroute.md](../../specs/enroute.md).

- **Ask:** "an independent coffee shop with an A grade, under 5 minutes out of my way". The route changes only after you confirm.
- **See:** one photo, checked against the next step of your route.
- **Discover:** opt-in suggestions as you walk, with no model call per location update.
- **Elevator reports:** a rider's "this elevator is out" is checked against the MTA feed, its history and other riders. A verified report re-plans saved step-free trips, and you accept or refuse the new plan.

## Run it

Needs Python 3.11 or newer. From this folder:

```bash
pip install -r requirements.txt
uvicorn backend.main:app --port 8000
```

Walking routes, Discover, elevator checks and subway trips work with no keys. Ask and See need AWS Bedrock, and checks run in a sandbox with an E2B key: see [docs/credentials.md](docs/credentials.md). The app is in [frontend/](frontend/README.md).

The elevator story, on saved data, with no keys and no internet:

```bash
python3 -m backend.elevator_demo
```

Tests, from the repository root: `python3 scripts/test.py`

## What other modules use

`service.py` is what the owner's host loads. The names and shapes come from [plan/SHARED.md](../../plan/SHARED.md).

| Name | What it does |
|---|---|
| `verify_elevator_out(report, inputs)` | The check. Pure code: no network, keys or model |
| `intake(photo, audio, text, *, kind)` | Photo or text to a draft report with exact quotes. Unread fields are `UNKNOWN`. Recordings are not read yet |
| `latest_departure(origin, destination, *, arrive_by, step_free, ban)` | Latest time to leave, from the MTA timetable |
| `route_affected(plan)` | Does an outage or verified report hit this plan? |
| `watch_trip(trip)` | Save a trip and re-check it every 5 minutes |
| `route.affected` | Event we publish, with `cause: report` or `city_change` |
| `report.verified`, `report.expired` | Events we listen to |

## Where things are

| Folder or file | What |
|---|---|
| `backend/` | API, chat agent, elevator check, trips, intake, sandbox |
| `navigation/` | Walking routes, place search, inspection grades |
| `intelligence/` | Photo checks, Discover rules |
| `frontend/` | The web app |
| `fixtures/` | Saved data. `elevator_cases.json` has the 36 labelled elevator cases |
| `docs/` | [API](docs/api-contracts.md), [elevator check](docs/elevators.md), [navigation](docs/navigation.md), [keys](docs/credentials.md) |
| `agent.py`, `test_agent.py` | The kit's starter example. Waypoint does not use them |

## Safety

- The model can only propose. Adding a stop or changing a saved trip needs the person's own tap.
- Code, not the model, writes report results and train times, and corrects grades and "added to your route" claims.
- We never say an elevator works or a route is safe. The MTA feed lists outages only.
- Photos are used once and never stored. Trips are kept in memory only.

## Limits

- **Not built:** the station layer for the owner's 3D card, `plan_route`, and reading voice recordings.
- The reports store is a local stand-in until the owner ships `foundation/reports.py`. In it, two browser sessions count as two riders.
- The check's score is on cases we wrote ourselves. It is not a measure of real reports.
- Face blur on the phone is not built yet, so use photos without faces.
- `latest_departure` covers the subway only, follows the timetable rather than live trains, and estimates the walk to a station.
- Without a Google key, places come from saved inspection data and detours are estimates.
