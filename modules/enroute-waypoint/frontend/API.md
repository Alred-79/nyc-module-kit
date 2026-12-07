# Frontend ↔ backend

The frontend runs in two modes, set by `VITE_API_MODE`:

- **mock** (default): everything is simulated in the browser. Every screen works, which makes it good for demos.
- **live**: Ask and stop confirmation go to Person 1's FastAPI app (`backend/main.py`). Features the backend doesn't have yet say so on screen; they never show made-up answers.

The adapter is `src/api/live.ts`. Backend shapes are copied from `backend/schemas.py`, so field names match: `place_id`, `{lat, lng}`, `detour_seconds`, `is_known_chain`, `municipal_data_available`.

## What live mode uses today

| Frontend action | Backend call | Notes |
|---|---|---|
| Ask | `POST /chat` `{message, trip_id, origin, destination, preferences}` | `preferences` maps to the backend's: `max_detour_seconds`, `exclude_chains` (= "Hide known chains"), `min_inspection_grade`, `discover_opt_in`. "Avoid" goes into the message text. `trip_id` is kept from the first reply |
| "Add stop" on a card | `POST /chat` "Add NAME (place_id ID) to my route as a stop." | Only the agent can propose a stop (`propose_stop`), so the app asks it to. The reply's `pending` opens the "Add to your route?" dialog |
| "Yes, add stop" | `POST /trips/{trip_id}/confirm` `{proposal_id, accept: true}` | The returned route's `stops` are drawn |
| "Not now" | `POST /trips/{trip_id}/confirm` `{proposal_id, accept: false}` | |
| Error messages | 503 → agent not configured (Bedrock), 409 → over the detour limit, 404 → trip lost (server restarted), 422 → bad setting | |

## Still needed from the backend (for Person 1, 2 and 3)

1. **A route.** Polyline and steps from Person 2's navigation. The app draws a straight line with an estimated time until then, and says so under the trip.
2. **Removing a stop** (and Undo). The ✕ and Undo are hidden in live mode until this exists.
3. **`POST /see`** around `intelligence/vision.analyze_photo` and `intelligence/safety.validate_vision_result`. The app already sends a JPEG shrunk to 1024 px with EXIF removed, plus GPS and the step index. Face blur on the phone is still to do. Suggested reply: Person 3's `{status, observed, explanation, direction_icon, fallback}`.
4. **`POST /discover`** (GPS update) around `intelligence/discovery.find_similar_places`. The app already applies the same 200 m and 2-minute rules first, so it calls this rarely.
5. **Optional `ui` in `/chat` replies,** from a `show_ui` tool. See `GENUI.md`. Until then the app picks the layout itself from the real `candidates`.
6. **Place lookup** for typed start points and destinations (the owner's address lookup). Until then the app knows a few landmarks (`src/lib/places.ts`).
7. **Mounting under `/api/enroute-waypoint/`** in the owner's host. Locally, the dev server strips that prefix and forwards to port 8000.

## Trying live mode without AWS keys

`dev/stand_in_backend.py` runs the team's real `backend/main.py` and replaces only the AI model, with a few keyword rules that call the same tools (`find_places`, `propose_stop`). Trips, preferences, proposals and confirmation are the team's own code.

```bash
pip install fastapi uvicorn
python3 modules/enroute-waypoint/frontend/dev/stand_in_backend.py          # :8000
cd modules/enroute-waypoint/frontend && VITE_API_MODE=live npm run dev      # :5173
```

Pick "Madison Square Park": the backend's sample places are next to it. With real Bedrock settings, run `uvicorn backend.main:app --port 8000` from `modules/enroute-waypoint` instead.
