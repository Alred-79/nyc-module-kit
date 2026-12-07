# NYC Waypoint frontend (Person 4)

Mobile-first React web app for Ask, See and Discover. It runs in a phone browser, with no app store needed.

## Run it

Needs Node 20 or newer.

```bash
cd modules/enroute-waypoint/frontend
npm install
cp .env.example .env.local      # optional; mock mode is the default
npm run dev                     # http://localhost:5173
npm test                        # logic tests, no keys needed
```

- **Mock mode** (default): canned responses, no backend and no keys. Every business in it is fictional, and the screen says "Simulated data".
- **Live mode**: set `VITE_API_MODE=live` and run Person 1's FastAPI backend on port 8000. Ask and stop confirmation then use the real agent. Without AWS keys, `python3 dev/stand_in_backend.py` runs the real backend with a stand-in model. Details and the list of missing endpoints are in `API.md`.

### On a phone

Phones share GPS and the camera only with **https** pages. `npm run dev:phone` serves the app on your network, but over plain http the app stays in the simulated NYC walk. For real GPS, use the owner's https host or a tunnel that gives you https.

## What's here

| Screen | What it does |
|---|---|
| Trip bar | Start point (typed when GPS is off) and destination, walking time and distance, route source and "as of" time, stops with ✕ to remove |
| Map | MapLibre map with the route line, stops, recommendations and your position. Falls back to a text route if the map can't load |
| ⛰ 3D | Tilted view with a sky, 3D buildings from the basemap, and each place as a column coloured by inspection grade (grey = no record). While walking, the camera follows behind you, facing the next step. Open with `#3d` to start in 3D |
| 💬 Ask | Chat with example prompts and a 🎤 button, recommendation cards (detour, inspection grade and date, sources), "Add stop" → confirm → route updates, with Undo |
| 📷 See | Next verified step with a direction arrow, take one photo, contextual help, falls back to the map when the photo doesn't match |
| ✨ Discover | Off by default. When on, a phone-side copy of Person 3's `intelligence/triggers.py` rules decides when to ask (200 m walked, 2 minutes after a suggestion) and shows a small notice |
| ⚙ Preferences | Longest detour, hide known chains, likes, things to avoid, simulated walk or GPS (with accuracy), and the demo walk |
| Demo walk | ⚙ → "Play the demo walk" runs the 5-step presentation storyboard by itself, with captions (mock mode only) |
| ✨ Generative layout (beta) | Switch at the top of Ask. The agent picks how to show each answer: choices, carousel, comparison table, detour bars. See `GENUI.md` |
| Everywhere | Offline notice, dark mode, "add to home screen", large tap targets and visible focus |

## Privacy and safety in the UI

- Photos are shrunk to 1024 px and re-encoded on the phone, which removes EXIF data (including GPS). The app doesn't store them.
- Location is used only in memory, with no history kept.
- The route changes only after "Yes, add stop".
- The app never fills in missing ratings, grades or detours. Missing data is labelled as missing.
- The app never says a crossing is safe.

## Files

- `src/api/types.ts` holds the shapes, and `API.md` describes the endpoints for Person 1
- `src/api/mock.ts` holds the fictional sample data
- `src/lib/` holds plain logic with tests: geometry, the Discover gate, formatting and image sizing
- `src/components/` holds the screens

## Still to do

- Connect See, Discover, routes and stop removal once those endpoints exist (see `API.md`)
- Test on a physical phone over https, and record the day-in-the-life video
- Plug into the owner's web app shell (`infra/`) once it exists
- If the team assigns them: the shared intake screen, elevator report card, "your route changed" notice and station-card fallbacks from `specs/enroute.md`

Basemap: [OpenFreeMap](https://openfreemap.org) (free, no key), set by `VITE_MAP_STYLE_URL`. Map library: MapLibre GL JS (BSD-3).
