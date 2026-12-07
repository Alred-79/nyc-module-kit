# Backend API (v0.2)

Source of truth: `backend/schemas.py`. Change it there and here together.
`backend/trip_tools.py` connects the endpoints to `navigation/` and `intelligence/`.

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/health` | | `{ok, bedrock_configured}` |
| POST | `/trips` | `{origin, destination, preferences?}` | `{trip_id, route}` |
| GET | `/trips/{trip_id}` | | `{trip_id, preferences, route, pending[]}` |
| POST | `/chat` | `{message, trip_id?, origin?, destination?, preferences?, location?, photo?, step_index?}` | `{trip_id, reply, candidates[], pending?}` |
| POST | `/see` | `{trip_id, photo, step_index, location?}` | the result of `intelligence.vision.analyze_photo`, plus `step_index` |
| POST | `/discover` | `{trip_id, location, preferences?}` | `{suggestions[], reason}` |
| POST | `/trips/{trip_id}/confirm` | `{proposal_id, accept}` | the updated `route` |
| POST | `/trips/{trip_id}/remove-stop` | `{place_id}` | the updated `route` |

- Points are `{lat, lng}`. `route.polyline` is a Google encoded polyline (precision 5).
- `photo` is a base64 image data URL, at most 5 MB. It is used once and never stored.
- `/see` returns `{status, observed, explanation, description, direction_icon, fallback, step_index}`. `description`
  ("This looks like the Brooklyn Bridge.") says what the photo seems to show, or is null. It never confirms a step:
  only a matching street sign makes `status` "supported".
- `preferences` replaces the saved ones, so send all of them: `max_detour_seconds`, `exclude_chains`,
  `min_inspection_grade`, `discover_opt_in`, `likes[]`, `cuisine`, `category`.
- The route changes only through `/confirm` and `/remove-stop`. `pending` means "show a confirm card".
- Errors: 404 unknown trip, proposal or stop; 409 over the detour limit; 422 bad input; 502 routing or
  photo service down (nothing changed); 503 Bedrock not configured.

## Discover

Send **every** location update to `/discover`, including the first. It never calls a model.
The first update only sets the starting point. `suggestions` has at most one place. When it is empty, `reason` is one of:

| `reason` | Meaning |
|---|---|
| `not_opted_in` | `discover_opt_in` is false |
| `navigation_inactive` | the trip has no route |
| `invalid_gps` | the position isn't usable |
| `baseline_required` | first update; starting point saved |
| `insufficient_movement` | under 200 m since the last check |
| `cooldown_active` | under 2 minutes since the last suggestion |
| `no_related_categories`, `no_eligible_candidates` | nothing suitable ahead |
| `search_unavailable` | the place search failed |
| `busy` | a chat turn is running for this trip; the next update will do |

To add a suggestion, ask in `/chat` (the agent calls `propose_stop` with its `place_id`), then `/confirm`.

## Agent tools

`get_route`, `find_places`, `get_municipal_data` (navigation), `find_similar_places`, `analyze_photo`
(intelligence) and `propose_stop(place_id)`. Saved limits always apply, whatever the model asks for, and
`propose_stop` accepts only places a search returned for this trip.
