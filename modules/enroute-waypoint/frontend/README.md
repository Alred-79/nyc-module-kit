# NYC Waypoint frontend (Person 4)

Mobile-first React web app for Ask, See and Discover, elevator reports and step-free subway trips. It runs in a phone browser, with no app store needed.

## Run it

Needs Node 20 or newer.

```bash
cd modules/enroute-waypoint/frontend
npm install
cp .env.example .env.local      # optional; mock mode is the default
npm run dev                     # http://localhost:5173
npm test                        # logic tests, no keys needed
```

- **Mock mode** (default): no backend and no keys. Walks use fictional places and say "Simulated data". The Subway tab replays real backend replies recorded on saved MTA data.
- **Live mode**: set `VITE_API_MODE=live` and run the team's backend on port 8000. Every screen then uses it. Without AWS keys, `python3 dev/stand_in_backend.py` runs the real backend with stand-ins for the two AI calls. Details are in `API.md`.

### On a phone

`npm run dev:phone` serves the app over https on your network, because phones allow GPS, the camera and the microphone only on secure pages. The steps and a checklist are in `PHONE_TEST.md`.

## What's here

| Screen | What it does |
|---|---|
| Trip bar | Start point (typed when GPS is off) and destination, walking time and distance, route source and "as of" time, stops with ✕ to remove |
| Map | MapLibre map with the route line, stops, recommendations and your position. Falls back to a text route if the map can't load |
| ⛰ 3D | Tilted view with a sky, 3D buildings from the basemap, and each place as a column coloured by inspection grade (grey = no record). While walking, the camera follows behind you, facing the next step. Open with `#3d` to start in 3D |
| 💬 Ask | Chat with example prompts and a 🎤 button, recommendation cards (detour, inspection grade and date, sources), "Add stop" → confirm → route updates, with Undo |
| 📷 See | Next verified step with a direction arrow. Take one photo: faces are blurred on the phone, then the backend checks it against the step. Falls back to the map when the photo doesn't match |
| ✨ Discover | Off by default. When on, location updates go to the backend, which applies the 200 m and 2-minute rules. Mock mode runs the same rules on the phone. Shows a small notice |
| 🚇 Subway → Report elevator | Type, speak or photograph a report. Check what was understood, fill in what's missing (which elevator, when), then submit. Shows the check result, its sources and times, and the station |
| 🚇 Subway → Step-free trip | Save a trip with an arrive-by time. It is re-checked every minute. A new plan shows old and new leave times with Accept and Refuse; nothing changes without a tap |
| 🚇 Subway → Station | The station layer in 2D (a side view of levels and elevator shafts) and text. MTA text is shown unaltered with its time |
| ⚙ Preferences | Longest detour, hide known chains, likes, things to avoid, simulated walk or GPS (with accuracy), and the demo walk |
| Demo walk | ⚙ → "Play the demo walk" runs the 5-step presentation storyboard by itself, with captions (mock mode only) |
| ✨ Generative layout (beta) | Switch at the top of Ask. The agent picks how to show each answer: choices, carousel, comparison table, detour bars. See `GENUI.md` |
| Everywhere | Offline notice, dark mode, "add to home screen", large tap targets and visible focus |

## Privacy and safety in the UI

- Photos are shrunk to 1024 px, faces are pixelated, and the photo is re-encoded, which removes EXIF data (including GPS), all on the phone. If the face check can't run, the photo is not sent. The face detector is MediaPipe's (Apache-2.0), served from our own build, not a CDN.
- Location is used only in memory, with no history kept.
- The route changes only after "Yes, add stop".
- The app never fills in missing ratings, grades or detours. Missing data is labelled as missing.
- The app never says a crossing is safe, never calls a route "safe", and never says an elevator is "working": an elevator missing from the MTA outage list is "no outage listed".

## Files

- `src/api/`: `live.ts` (walks, Ask, See, Discover), `subway.ts` (elevators, reports, trips), `mock.ts` and `fixtures/` for mock mode
- `src/lib/`: plain logic with tests (geometry, Discover rules, face-blur geometry, polyline decoding, formatting)
- `src/components/`: the walk screens; `src/subway/`: report, trip and station screens
- `src/station/`: the station layer (`STATION_LAYER` LayerSpec, the model, 2D and text versions, snapshot tests)
- `dev/stand_in_backend.py`: the real backend with stand-in AI, for testing live mode

## Still to do

- Run `PHONE_TEST.md` on a real iPhone and Android phone, and record the day-in-the-life video
- The station layer's 3D version, once the owner's card shell (`infra/cards/shell/`) exists; the station data it needs is listed in `API.md`
- Plug into the owner's web app shell (`infra/`) once it exists

Basemap: [OpenFreeMap](https://openfreemap.org) (free, no key), set by `VITE_MAP_STYLE_URL`. Map library: MapLibre GL JS (BSD-3).
