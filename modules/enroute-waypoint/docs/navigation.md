# Navigation and municipal data (`navigation/`)

Owner: Person 2. Everything here uses only the Python standard library.

## What it does

`find_places` follows this pipeline (`navigation/search.py`):

1. Get the walking route (Google Routes API, walking mode).
2. Collect candidates along it.
   - Google Places Text Search, using "search along route" with the route polyline.
   - NYC mode, food requests only: DOHMH restaurant inspection records inside a 150 m corridor
     around the route.
3. Merge the two lists. A Google place gets a DOHMH record only when both the name and the
   location match, within 100 m. This keeps two "Joe's Pizza" from being mixed up.
4. Remove places that don't qualify:
   - known chains, when `exclude_chains` is on
   - places Google marks as closed
   - places below `min_inspection_grade`
5. Shortlist at most 8 candidates by straight-line detour estimate. This step is free.
6. Get real walking times from 2 Routes matrix calls (2n+1 elements):
   `detour = (origin→stop + stop→destination) − origin→destination`.
7. Drop anything over `max_detour_seconds`, rank, and return at most 3 (Ask) or 5 (Discover).

Ranking order:

1. Known chains last.
2. Detour, in 2-minute buckets.
3. Higher rating.
4. Better grade.

Missing ratings and grades sort last. They are never filled in.

## Modes

| Mode | When | Data |
|---|---|---|
| `nyc` | key set, origin and destination inside NYC | DOHMH + Google Places + Google Routes |
| `local` | key set, route outside NYC | Google Places + Google Routes; municipal fields `not_applicable` |
| `osm` | no `GOOGLE_MAPS_API_KEY` | walking route from OpenStreetMap through OSRM (`source: "openstreetmap"`); places and detour times as in `offline`. If the server fails, the route is the `offline` one |
| `offline` | `NAV_MODE=offline` (no network) | the saved DOHMH snapshot (Flatiron → Union Square), simulated places, straight-line times; every result has `source: "simulated"`. Only Union Square → Madison Square Park has steps, each labelled "demo directions" |

## Wiring (Person 1)

```python
from navigation.tools import NavigationTools

nav = NavigationTools(get_endpoints=lambda: ((o.lat, o.lng), (d.lat, d.lng)) if trip.route else None,
                     get_position=lambda: last_gps_or_none)
tools = nav.agent_tools()   # get_route, find_places, get_municipal_data: same names and args as mock_tools
```

- `find_places` also takes an optional `min_inspection_grade` (`"A"`, `"B"` or `"C"`).
- Confirm step: `nav.route_with_stops([(lat, lng), ...])` re-routes through the confirmed stops.
  Stops are put in the order you reach them along the route. The destination never changes.
- Errors never raise into the agent:
  - `find_places` returns `[]` and sets `nav.last_error`.
  - `nav.last_notes` holds caveats, such as "inspection data unavailable".

## Discover (Person 3)

Pass `nav.discovery_candidates` as `find_candidates(categories)`. It:

- searches only the part of the route still ahead of `get_position()`
- measures detours from the current position
- returns at most 5 places, each with a `category` field
- skips known chains
- makes at most 3 Places calls per trigger

## Candidate fields (Person 4)

| Field | Meaning |
|---|---|
| `place_id` | Google place ID, or `dohmh:<CAMIS>` for an inspection record that matched no Google place |
| `detour_seconds` | Real extra walking time; in offline mode, a straight-line estimate |
| `rating`, `user_rating_count`, `open_now` | From Google; `null` when unknown. Display live only, never store |
| `is_known_chain` | `true` = on our list. `false` = not on our list. That is **not** the same as verified independent |
| `inspection_status` | `graded` · `no_letter_grade` (N/Z/P) · `not_yet_inspected` · `no_record` (none found, which is not proof there is none) · `unavailable` (API down) · `not_applicable` (outside NYC or not food) |
| `inspection_grade`, `inspection_date` | Latest A/B/C grade, and the date it was given. Show the date: a grade describes a past inspection, not current conditions |
| `municipal_source` | Dataset and fetch date, for the card's provenance line |
| `source` | `nyc-dohmh+google-places`, `nyc-dohmh`, `google-places` or `simulated` |

## Environment

```
GOOGLE_MAPS_API_KEY=     # Routes API + Places API (New) enabled; restrict the key to these two
SOCRATA_APP_TOKEN=       # optional; without it NYC Open Data throttles and sometimes returns 503
NAV_MODE=auto            # auto | nyc | local | osm | offline
OSRM_BASE_URL=           # optional; default https://routing.openstreetmap.de/routed-foot
KNOWN_CHAINS_FILE=       # optional extra chain names, one per line
```

## Sources and limits

- **NYC DOHMH Restaurant Inspection Results** ([43nn-pn8j](https://data.cityofnewyork.us/d/43nn-pn8j))
  - Public API, no key. Catalog last updated 2026-11-30.
  - Terms: NYC Open Data terms of use (open, attribution expected).
  - The dataset has one row per violation. We group the rows by inspection and keep one record
    per CAMIS (the restaurant's permit ID).
  - Inspection date `1900-01-01` means the place has not been inspected yet.
  - Name-only lookups match exact names only. Partial-name scans time out on Socrata.
- **Google Places API (New)** and **Google Routes API**
  - Used inside this module only. Results are displayed live, and nothing is stored except place
    IDs (`plan/SHARED.md`, data rules).
  - Google data never goes into shared cards or reports.
  - The offline fixture contains no Google data.
- **OpenStreetMap walking routes** (`navigation/osrm.py`)
  - Data © OpenStreetMap contributors, ODbL. Show that credit with the route.
  - The default server is FOSSGIS's free public one: shared, no uptime promise, light use only (at most one
    request a second). We call it once per new route or stop change, never per location update.
  - It receives the start, stops and destination. Run your own OSRM and set `OSRM_BASE_URL` before real users.
  - Many NYC sidewalks have no name in OSM. Those parts say "Follow the path on the map", and See can't confirm them.
- **The chain list** is hand-written (`navigation/chains.py`) and will miss small local chains.
  Prefix matching can wrongly flag an independent business that starts with a chain's name.
  A known example is "Subway Inn".
- **Corridor width** is fixed at 150 m.
- **The NYC/local switch** uses a bounding box around the five boroughs. Edges in New Jersey and
  Nassau County count as NYC, and DOHMH then simply finds nothing there.
- **Live Google calls have only been tested against recorded response shapes.** They still need a
  run with a real key.
