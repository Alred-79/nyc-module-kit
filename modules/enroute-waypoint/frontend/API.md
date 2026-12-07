# Frontend ↔ backend

The app runs in two modes, set by `VITE_API_MODE`:

- **mock** (default): no backend needed. Walks use made-up places. The Subway tab replays real backend replies recorded on the MTA data saved on 7 December (`src/api/fixtures/subway.json`), with made-up riders. Every screen says it is simulated or replayed.
- **live**: everything goes to the team's backend (`backend/main.py`, API v0.3 in `../docs/api-contracts.md`).

`src/api/live.ts` and `src/api/subway.ts` turn backend shapes into the app's; screens never read raw backend JSON except the MTA text, which is shown unaltered.

## What each screen calls (live mode)

| Screen | Calls | Notes |
|---|---|---|
| Plan a walk | `POST /trips` | Typed places are matched to a few landmarks (`src/lib/places.ts`) until address lookup exists. The route polyline and step positions come from the backend |
| Ask | `POST /chat` | All preferences are sent every time (the backend replaces them). "Avoid" goes into the message text |
| "Add stop" on a card | `POST /chat` "Add NAME (place_id ID) to my route as a stop." | Only the agent can propose a stop. Its `pending` opens "Add to your route?" |
| Yes / Not now | `POST /trips/{id}/confirm` `{proposal_id, accept}` | |
| ✕ on a stop, Undo | `POST /trips/{id}/remove-stop` `{place_id}` | |
| See | `POST /see` | The photo is shrunk, face-blurred and EXIF-free before sending. `status: "supported"` shows the match; anything else shows "follow the map". `description` is shown, and never as a confirmation |
| Discover | `POST /discover`, on every location update (at most one every 3 s) | The backend applies the 200 m and 2-minute rules. Reason codes are shown in plain words |
| Report elevator | `POST /intake` → person checks it → `POST /reports` → `GET /elevators` | Nothing is reported until "Submit report". Missing fields are filled in by the person |
| Step-free trip | `POST /transit-trips`, `GET /transit-trips/{id}` every minute, `POST /transit-trips/{id}/confirm` | A `replan` shows old and new leave times. The trip changes only on Accept |
| Station | `GET /elevators?station=` | The 2D and text station layer |

## Rules the screens keep

- The MTA's `mta` line is shown word for word ("no outage listed, as of 14:21"). The app never says "working". The legend has no such status.
- Missing data says it's missing: "no rating", "No city inspection record found", "not in your report", "Detour time unknown".
- A route or saved trip changes only after a tap.
- Step-free trips are "candidate step-free route", never "safe".
- Photos never leave the phone without the face check. If it can't run, the photo isn't sent.

## For Person 1: station data the station layer needs

The 2D and text layer work today from `/elevators`. To make them exact, and to feed the owner's 3D card shell, we need:

1. **Levels per elevator:** `from_level` and `to_level` (street, mezzanine or platform). Today the app reads them from the MTA's `serving` sentence, which can miss unusual wording.
2. **Platform direction and lines per end:** for example `{"direction": "Coney Island-bound", "lines": ["F"]}`, instead of reading "-bound" out of text.
3. **Station position:** the complex id and centre point from MTA stations (`39hk-dx4f`), plus street entrances with a step-free flag from MTA entrances (`i9wp-a4ja`), to place the layer on a map or the 3D card.
4. **Accessible platforms:** which platforms and directions the MTA lists as accessible (the step-free rule in `docs/elevators.md` already uses this).
5. **Current and planned outages apart:** today planned outages are only in `evidence` (`isupcomingoutage: "Y"`); a `planned` list per elevator would be clearer.
6. **One `station_card(station)` function:** returns this model, so the card shell, the app and outside AIs share it (plan/SHARED.md lists `station_card` as the layer source).
7. **Matching station names:** `/elevators?station=Kings Hwy (F)` answers UNKNOWN, while `/transit-trips` accepts "Kings Hwy (F)". Accepting the line-suffixed names in `/elevators` too would let the trip screen link straight to its stations.

## Trying live mode without AWS keys

`dev/stand_in_backend.py` runs the team's real `backend/main.py` with stand-ins for the two AI calls (chat and photo reading). Everything else is the team's code, on saved data (`NAV_MODE=offline`).

```bash
pip install fastapi uvicorn pillow
python3 modules/enroute-waypoint/frontend/dev/stand_in_backend.py          # :8000
cd modules/enroute-waypoint/frontend && VITE_API_MODE=live npm run dev      # :5173
```

Pick "Madison Square Park": the saved sample places are next to it. With real AWS settings, run `uvicorn backend.main:app --port 8000` from `modules/enroute-waypoint` instead.
