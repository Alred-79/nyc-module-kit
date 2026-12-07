# Backend API (v0.3)

Source of truth: `backend/schemas.py`. Change it there and here together.
`backend/trip_tools.py` connects the endpoints to `navigation/` and `intelligence/`.

| Method | Path | Body | Returns |
|---|---|---|---|
| GET | `/health` | | `{ok, bedrock_configured, sandbox_configured}` |
| POST | `/trips` | `{origin, destination, preferences?}` | `{trip_id, route}` |
| GET | `/trips/{trip_id}` | | `{trip_id, preferences, route, pending[]}` |
| POST | `/chat` | `{message, trip_id?, origin?, destination?, preferences?, location?, photo?, step_index?}` | `{trip_id, reply, candidates[], pending?}` |
| POST | `/see` | `{trip_id, photo, step_index, location?}` | the result of `intelligence.vision.analyze_photo`, plus `step_index` |
| POST | `/discover` | `{trip_id, location, preferences?}` | `{suggestions[], reason}` |
| POST | `/trips/{trip_id}/confirm` | `{proposal_id, accept}` | the updated `route` |
| POST | `/trips/{trip_id}/remove-stop` | `{place_id}` | the updated `route` |
| GET | `/elevators?station=` | | reply: a station's elevators, MTA outages and rider reports |
| POST | `/intake` | `{text}` or `{photo}`, `kind?` | reply: draft report, quotes, `missing[]`, `choices[]`; submits nothing |
| POST | `/reports` | `{equipment_id, session_id, observed_at?, channel?, media_hash?, parse_confidence?}` | `{report, verification, sandbox}` |
| POST | `/latest-departure` | `{origin, destination, arrive_by, step_free?}` | reply: `{leave_at, arrive_at, legs[], label}` |
| POST | `/route-affected` | `{plan}` | reply: `{affected, severity, legs[], change_ids[], why}` |
| POST | `/transit-trips` | same as `/latest-departure`, plus `session_id?` | reply: the saved trip |
| GET | `/transit-trips/{trip_id}` | | the saved trip, re-checked; `replan` holds a proposed plan |
| POST | `/transit-trips/{trip_id}/confirm` | `{proposal_id, accept}` | the saved trip |

- Points are `{lat, lng}`. `route.polyline` is a Google encoded polyline (precision 5).
- `photo` is a base64 image data URL, at most 5 MB. It is used once and never stored.
- `/see` returns `{status, observed, explanation, description, direction_icon, fallback, step_index}`. `description`
  ("This looks like the Brooklyn Bridge.") says what the photo seems to show, or is null. It never confirms a step:
  only a matching street sign makes `status` "supported".
- `preferences` replaces the saved ones, so send all of them: `max_detour_seconds`, `exclude_chains`,
  `min_inspection_grade`, `discover_opt_in`, `likes[]`, `cuisine`, `category`.
- The route changes only through `/confirm` and `/remove-stop`. `pending` means "show a confirm card".
- `reply` in `/chat` is plain text with no Markdown. The backend corrects grades, detour minutes and claims that an
  unconfirmed stop was added, and writes elevator results and train times itself.
- A "reply" from the elevator and trip endpoints is `{answer, reason, as_of, evidence[], status}`. `answer` is
  `"UNKNOWN"` when the data can't support one. See [elevators.md](elevators.md).
- `origin` and `destination` for subway trips are a station name (`"Kings Hwy (F)"`), `{station_id}` or `{lat, lon}`.
  `session_id` is the app's `trip_id`.
- Errors: 429 too many reports or the model is busy; 404 unknown trip, proposal or stop; 409 over the detour limit; 422 bad input; 502 routing or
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
(intelligence), `propose_stop(place_id)`, and `elevator_status`, `verify_elevator_out`, `latest_departure`,
`watch_trip` and `route_affected` (subway). Saved limits always apply, whatever the model asks for, and
`propose_stop` accepts only places a search returned for this trip.
