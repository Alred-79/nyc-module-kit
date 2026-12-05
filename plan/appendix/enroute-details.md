# enRoute: Team Plan

Module: enroute-waypoint

> **Override (2026-12-05). The shared plan is now "check a claim" ([THESIS.md](../THESIS.md)). This note and [enroute.md](../enroute.md) override everything below, including the 2026-12-04 notes.**
> - **Must ship (five):** shared `intake` (photo, voice or text, on-device face blur, photos dropped after parsing) used by all four teams; `verify_elevator_out` checked in E2B against the MTA feed and its history, with at least 10 replay fixtures; the station layer as a `LayerSpec` on the owner's card shell (`infra/cards/shell/`); `route_affected` and `latest_departure` update on a verified report; Ask, See and Discover.
> - **Later:** AR-lite, shade walks, extra 3D, Trip Watch extras (slip ledger, overnight checks), e-bike, and Building and Station X-ray as card layers. **Dropped:** crowd sidewalk reports and shade reports.
> - **Wording:** MTA rows unaltered with "as of hh:mm"; seeded reports say "replayed"; a report that disagrees with the MTA is `verified` with `official_status: disagrees`, never "contradicted"; reroutes are "candidate" routes.
> - **Evals:** report-verification items replace the "matters for this trip" judge; about 10 poisoned reports join the shared 60-case attack suite.
> - **Demo:** [INTEGRATION.md](../INTEGRATION.md) §1, not X-ray. Day 1: the MTA elevator feed returned 403 earlier; check it with a key.

> **Ownership changes (2026-12-04). These override anything below.**
> - **Address lookup / place graph (`place_lookup`)** is now the owner's, in `foundation/places.py`. enRoute calls it like every team. The place-graph design below is kept as input for the owner.
> - **Apartment video intake** moved to Home & Housing as `video_intake(video, *, kind="apartment_walkthrough")`. The video design, evals and privacy rules below are kept for that team.
> - **Earnings-screenshot intake** moved to Deadlines as `earnings_intake(photo)`. Its eval and privacy rules below are kept for that team.
> - enRoute owns `intake` (photo, voice or text). As of 2026-12-05 it is a must-ship shared by all four teams; text may be sent over MCP (SHARED §7).
> - **Required:** Ask, See, Discover, Trip Watch (with step-free), and `plan_route` / `route_affected` on open data (MTA timetables, Transitous).
> - **Later (2026-12-05):** Building X-ray and Station X-ray as card layers, e-bike routes. E2B is now required for `verify_elevator_out`.
> - **Google Places and Routes** are allowed inside this module for Ask, See and Discover. They never reach `plan_route`, `route_affected` or any shared Fact.
> - The **web app shell** and the **MCP server** are the owner's (`infra/`), not Borough Buddy's. enRoute plugs its screens and tools into them.


Branch: `enroute`. Copy this file to `specs/enroute.md` on your branch and edit it into your spec PR.

> FIXED items come from [SHARED.md](SHARED.md); everything else is a suggested approach your team may change.

> **Focus update (2026-12-04). Superseded by the 2026-12-05 override above wherever they differ.** Ask, See and Discover on the way, plus a Trip Watch that remembers how each elevator really behaves and re-plans saved step-free trips before you leave.
>
> - **Signatures:** **Elevator slip memory (memory, joins).** Every MTA return estimate is saved each time it changes, joined to the entrance and the route, so a card can say "MTA estimate; moved 3 times" and whether this elevator is usually out. **Overnight Trip Watch (acting unasked, bounded autonomy).** Saved step-free trips are checked overnight and at T-60 and T-15. Under a no-stairs grant the switch happens on its own, with a receipt and Undo, and `route_affected` tells other teams.
> - **Must ship:** Ask, See and Discover, as you designed them; Trip Watch: step-free routes on live outage state, checks overnight, at T-60 and at T-15; Slip ledger and baselines ("moved N times", "usually out?") with an E2B backtest; plan_route and route_affected on open data, for other teams; Saved test data so every demo and test runs without live feeds.
> - **Later ideas:** Station X-ray (first in line; it reuses the slip ledger); Building X-ray (one lookup; an open-data MCP server can do most of it); Snap-a-Notice; E-bike routes.
> - Full reasoning: [FOCUS.md](../FOCUS.md). The platform, the "Claude can't do this" standard and the standout use cases: [PLATFORM.md](../PLATFORM.md).

## What we are building

enRoute is the part of the NYC agent that gets you there and tells you what you are looking at. You give it a trip (typed, spoken, or a photo of a notice or flyer). It plans a route on open transit data, keeps watching that route until you arrive, and tells you only when something actually got worse for *your* legs at *your* time. Then it proposes a fix, and nothing changes until you approve it.

- **Trip Watch.** Saved trips are re-checked when a new MTA alert, elevator outage, street closure or permitted event lands, and again 60 and 15 minutes before departure. It alerts only if the trip got worse, and proposes a re-plan for approval.
- **Step-free routing.** Elevator rules for wheelchair users and parents with strollers, ported from the open-source stepfree project (MIT, TypeScript) to tested Python.
- **Building X-ray.** Point the phone at a building. GPS, compass and the city's building footprints work out which building it is; if unsure, you tap one of 2 or 3 candidates. A card lays the city's record over the still photo (open HPD and DOB violations, active permits, how long the sidewalk shed has been up, heat complaints this season, restaurant grade, a pending liquor licence, upcoming OATH hearings, what changed this month). One tap watches the building. This is a still frame plus an overlay in a browser tab, not true AR.
- **Station X-ray.** The same page pointed at a subway entrance: lines, entry or exit, the elevator status with "estimate moved N times", next trains "as of HH:MM", and the nearest step-free alternative.
- **Intake.** Photo, voice and video in, structured facts out, each with its quoted source text. (Apartment video and earnings screenshots have moved to Home & Housing and Deadlines; see the note at the top.)
- **Ask and Discover.** "Independent coffee on my way to the Met, at most 5 extra minutes", with real walking detours. Discover (suggestions along the route) is opt-in and off by default.
- **Destination card.** Closures, permits, events, restrooms and the weather when you arrive.
- **E-bike profile** for delivery riders: street routing that avoids blocks closed right now.

Every route we show is labelled "candidate route", carries the age of each feed it used, and cites the rows behind every number.

## Sponsor tools

| Sponsor | What enRoute uses it for | Not used for |
|---|---|---|
| **LangChain Deep Agents** | The open-ended steps only: "does this change matter for this trip?", picking among re-plan options and writing the one-line trade-off, reading untrusted photos in `intake`, ranking Ask results. `interrupt_on` pauses before any re-plan, calendar file or shared ETA draft, with a checkpointer so the T-15 check knows what the T-60 check already said | Step-free rules, ray casting, overlap matching, slip counting, timers. Those are plain code with tests (SHARED §5.4) |
| **E2B** (optional; E2B's cloud, called by API) | Eval runs over recorded feed history; the backfill of monthly elevator availability (`rc78-7x78`); agent-written analysis ("chart how often the elevators on my commute were out last month") | Never sees user accounts, tokens or saved trips |
| **AWS Bedrock** | Every model call: text for relevance and trade-offs, vision for intake | |
| **AWS DynamoDB, S3, SES, EC2** | Trips, watches and the slip ledger (DynamoDB); fixtures, footprint and entrance caches (S3); alert email when the brief is missing (SES); the one shared service (EC2) | |

## Data sources

Checked live on 2026-12-04 unless marked otherwise. "Key?" means an API key or account is needed.

| Source | ID / URL | Key? | Seen on 2026-12-04 | Notes |
|---|---|---|---|---|
| MTA elevator and escalator outages, current | MTA ENE feed `nyct%2Fnyct_ene.json` (api-endpoint.mta.info) | MTA developer terms | 220 rows: 30 out now, 190 upcoming | Label return dates "MTA estimate". No MTA logo |
| MTA outages, upcoming | `nyct%2Fnyct_ene_upcoming.json` | Same | 190 rows, all starting 22:00–04:00 | Planned work is overnight |
| MTA equipment list | `nyct%2Fnyct_ene_equipments.json` | Same | 707 units (430 elevators, 398 ADA) | GTFS stop, lines served, next ADA stop, `alternativeroute` text |
| MTA subway alerts | `camsys%2Fsubway-alerts.json` | Same | 185 alerts | `active_period`, `informed_entity`, Mercury `alert_type`. The official text |
| MTA GTFS-RT trip updates | `nyct%2Fgtfs-ace` and other line feeds | Same | 30 s, protobuf | `gtfs-realtime-bindings`, imported lazily |
| MTA static GTFS | MTA developer resources | Same | n/a | Not yet checked |
| Subway stations | data.ny.gov `39hk-dx4f` | Socrata token | 496 rows; 166 fully ADA, 8 partial | `ada_northbound` / `ada_southbound` |
| Subway entrances and exits | data.ny.gov `i9wp-a4ja` | Token | 2,120 entrances; yearly snapshot, last updated 2025-12-05 | 102 Elevator-type, 48 exit only. **No entrance ID and no ADA field** |
| Elevator availability, monthly | data.ny.gov `rc78-7x78` | Token | Latest month 2026-10 | Baseline for "is this elevator usually out?" |
| Transitous (MOTIS) | `api.transitous.org/api/v5/plan` | No; contact in user agent | ~1.0 s; subway legs `realTime: false` | Non-commercial, request budget (check its current usage policy) |
| Walking routes | OSRM on a downloaded OSM extract; FOSSGIS `routing.openstreetmap.de` for development only | No | 0.4–0.6 s | Never call Overpass or Nominatim public servers |
| NYC GeoSearch v2 | via `foundation/places.py` | No | 0.32 s | Returns BIN and BBL |
| Building footprints | NYC `5zhs-2jue` (the old `5zhs-sfn5` is gone) | Token | 1,082,914 rows, updated 2026-12-01 | `bin`, `base_bbl`, `height_roof`. `within_circle` returned nothing; a bbox `intersects` query worked |
| Sidewalk sheds | DOB NOW permits `rbx6-tga4`, `work_type='Sidewalk Shed'`; older BIS-era permits `ipu4-2q9a` | Token | 115,850 shed rows, newest issued 2026-12-03 | No separate shed dataset exists |
| Pending liquor licences | NY State SLA `f8i8-k2gm` (active: `9s3h-dpkz`) | Token | Updated 2026-12-04 | No BIN field confirmed; match by geocoded address |
| OATH hearings | `jz4z-kudi`, read through Deadlines' `deadlines_for` | n/a | Updated 2026-12-04 | We don't re-fetch |
| HPD violations, heat complaints, DOB permits | through Home & Housing's `whats_new` | n/a | Their recorder | Aggregate count queries on `wvxf-dwi5` returned 503, so counts are done in code |
| Restaurant inspections | NYC `43nn-pn8j` | Token | Latest 2026-12-02 | Heavy aggregate queries return 503; use plain ordered queries |
| Street closures by block | NYC `i6b5-j7bu` | Token | 2,808 rows; work dates out to 2027-03 | Keyed by LION `segmentid`; updates weekly |
| Permitted events | NYC `tvpp-9vvx` | Token | 1,611 events in the week of 12/4 | No coordinates: `event_location` is free text |
| Street construction permits | NYC `tqtj-sjs8` | Token | Daily | A permit is not a closure. Note only, never a ban |
| Bike routes | NYC `mzxg-pwib` | Token | Updated 2026-07-24 | Lane type per segment |
| Public restrooms | NYC `i7jb-7jku` | Token | 1,100 rows, 998 operational; catalog updated 2026-11-04 | `changing_stations`, accessibility fields |
| Accessible pedestrian signals | NYC `de3m-c5p4` | Token | 4,556 signals | Stretch |
| Weather and alerts | `api.weather.gov` points, hourly forecast, `alerts/active?point=` | Contact in user agent | HTTP 200 | Quote alert text with its time, never paraphrase it into advice |
| Citi Bike | GBFS `station_status.json` | No | 2,520 stations | "as of HH:MM", never "live" |
| E-bike charging or swap | none | n/a | No dataset found in the catalog | The card says "no official charging data yet" |
| Google Places (optional) | Google Maps Platform | Key, billed | n/a | **Inside this module only, for live display, storing nothing beyond place IDs.** Never enters the shared layer (SHARED rule 8). No Street View |

## Why it matters

Map apps plan a trip once. They don't keep watching *your* saved trip, they don't know that the elevator at your transfer has had its return date pushed back three times, and they don't tell you what the city's records say about the building in front of you. NYC publishes all of that as open data, but nobody joins it to one person's plans. Riders who depend on elevators pay the highest price for a stale map.

## Users

Fictional personas the builders play:

| Persona | Need |
|---|---|
| **Dana**, commuter (Astoria to Midtown, N/W at 8:10) | Hear about trouble only if it changes her morning |
| **Marcus**, wheelchair user | *Requires* a working elevator for every line he boards, transfers to or exits at |
| **Priya**, parent with a stroller | *Prefers* elevators; can take one short stair carry |
| **Tomás**, new arrival | Moves around with screenshots and photos; apartment hunting |
| **Keisha**, nurse, shift ends 23:30 | Planned elevator work and night service changes hit exactly her trip |
| **Dana, going to a hearing** | An OATH hearing at 9:30 found by Deadlines; being late has consequences |
| **Rosa**, e-bike delivery rider | Routes that avoid blocks closed right now; later, a pay check (Deadlines) |
| **A street vendor** (through Deadlines) | A cart move on a vending day |

## Standout use cases

Each reads trigger → agent → approval → outcome. Station names are illustrative.

1. **Knowing when to stay quiet (Dana).** A "Planned - Stops Skipped" alert on the N overlaps her 8:10 trip, but the skipped stops are ones she rides through. Code finds the time overlap; the relevance step reads `informed_entity` and decides it does not affect her. **No card.** The check is logged for the eval set. The next day a "Part Suspended" alert covers her segment: the trip goes AT_RISK and she gets two labelled options ("Fastest", "Fewer transfers") with minutes and as-of times. She taps one; the trip and its `.ics` file update; `plan.changed` goes to the brief.
2. **Elevator out at a transfer (Marcus). Our main demo.** On a replay of recorded MTA history, an overnight outage hits the transfer on his 05:30 step-free trip. The step-free rules block that transfer. The card says "MTA estimate; this estimate has moved N times" (from the slip ledger). The re-planner bans the station and finds another step-free path; code confirms every station on it has a working ADA elevator for each line used. One approval through the ledger; `route.affected` is published. The screen says "Replay of recorded data".
3. **Stroller trip to the zoo (Priya).** Elevators preferred, not required. An escalator outage is shown but never blocks. The destination card shows the nearest operational restroom with a changing station, a permitted event with its street closure, and rain from 13:00. Approval only for writing the calendar file. Trip Watch now covers the closure.
4. **Photo to trip to detour (Tomás).** He photographs a flyer ("Free ESL class, Queens Library, Jamaica, Tue 6pm"). `intake` drafts {title, place, time} with each field's quoted text. He asks for a cheap independent place to eat, at most 5 extra minutes. Ask finds places along the route, drops names on a configurable chain list, computes real walking detours and shows the latest inspection grade. He confirms the drafted trip.
5. **Late-night worker (Keisha).** At T-60 the watch finds a planned outage at her transfer and a GTFS-RT delay worse than that line's usual delay at that hour and weekday. It offers "Fewer transfers" and a Citi Bike option with dock counts "as of 22:31". She can photograph a service-change poster and ask "does this affect me?": the photo is used only to find the matching official alert, and the card cites that alert, not the poster.
6. **Going to a hearing (Dana).** A photo of a hearing notice becomes a draft trip with arrive-by 30 minutes early; the date goes to Deadlines. The destination card shows permits on the building, nearby closures, restrooms within 800 m (or "none in the city dataset") and the weather at arrival. T-60 and T-15 checks are scheduled; a new suspension moves the leave time earlier through a re-plan card.
7. **Group meetup re-plan (with Borough Buddy, SHARED flow 3).** A closure lands near a confirmed meetup. Each member's route is checked from their rough area (NTA), never a home address. `route_affected` returns `severity: warn` for two members; we publish `route.affected`; Borough Buddy re-proposes; each member approves their own change.
8. **Building X-ray (Tomás, apartment hunting). Later idea, as a layer on the owner's card shell; not in the shared demo.** Across the street from a walk-up with a shed, he taps "X-ray". Code takes the GPS fix and compass heading, snaps the fix to the sidewalk and casts a ray through the nearby footprints. If the top candidate isn't clearly ahead, he taps one of 2 or 3 outlines on a mini-map. `building_card(bin)` fills in, every line with its cite and age (for example: open HPD violations by class, "sidewalk shed up at least N days", heat complaints since Oct 1, a pending liquor licence, an OATH hearing date, new DOB permits this month). "Watch this building" asks once and, only on that tap, posts the optional `building.watched` event.
9. **Apartment video (moved).** Video intake for the apartment video case file now belongs to Home & Housing (SHARED flow 11). We no longer build it.
10. **Station X-ray (Marcus, SHARED flow 13).** At the Lexington Av/51–53 Sts complex he points his phone at an entrance. The page shows the 2 or 3 nearest entrances in the cone; he taps one. `station_card` returns the lines, entry/exit, the elevator status at this entrance (or "elevators at this station" if the match is fuzzy), the slip count, next trains and a step-free alternative if needed. "Watch my trip from here" proposes a Trip Watch through the ledger.
11. **Delivery rider (Rosa, with Deadlines; SHARED flows 14 and 15).** `plan_route(..., profile="ebike")` routes on streets only, bans segments closed at the leg's time, prefers bike lanes, notes nearby construction permits and quotes any NWS alert. Her pay statement is read by Deadlines' own earnings intake, not ours.
12. **Vendor day (Deadlines, SHARED flow 6, stretch).** Deadlines calls `plan_route` for the cart move and `watch_trip` for the vending street; a closure sends `route.affected` to Deadlines.

## Features: demo day vs stretch

| Feature | Demo day | Stretch |
|---|---|---|
| Place graph (`place_lookup`), **now the owner's** | Address to Place with BIN, BBL, NTA, CB, precinct, stations, ADA elevators, street segments; cached | Intersections, landmarks, batch lookup |
| Routes (`plan_route`) | Transitous plus walking; `step_free`, `arrive_by`, `ban`, `profile`; options labelled Fastest / Step-free / Fewer transfers | Self-hosted MOTIS; bus legs with Bus Time |
| Step-free rules | Full stepfree port, unknown-line rule, data age limit | Direction-aware (`ada_northbound`/`ada_southbound`); accessible pedestrian signals |
| Trip Watch | State machine; alerts, elevators, closures, events; T-60 and T-15 checks; worse-than-usual delay baseline; re-plan card | Citi Bike dock watch; T-24h day brief |
| Slip ledger | Promised vs actual return for every recorded outage; "moved N times"; `elevator.slipped` | Per-station reliability page from `rc78-7x78` |
| Destination card | Closures, events, restrooms, weather, DOB permits via `whats_new` | NWS heat or cold notes; nearest step-free entrance |
| Intake | Notice or flyer photo to draft trip; poster photo to official alert; voice via browser Web Speech; (video defects moved to Home & Housing; earnings screenshot moved to Deadlines) | Local Whisper; native video vs frames comparison |
| Building X-ray (later; a card layer) | Browser-tab page, sensors, ray cast, 2–3 candidates, mini-map fallback, `building_card`, "Watch this building", route arrow when a trip is active. Demo on a recorded walk | Live camera preview with outline; house-number OCR; live on stage |
| Station X-ray (later; the must-ship station layer comes first) | Entrance ray cast, `station_card`, one-tap Trip Watch. Demo on the recorded walk | Direction-aware lines; live on stage |
| E-bike profile | Closure bans, lane preference, construction note, NWS quotes, "no official charging data yet" | Shift-area watch |
| Ask / Discover | Real detours, chain filter; Discover opt-in with distance and cooldown | Audio-first glance card |
| Calendar and sharing | Local `.ics` (tier L); ETA share as a draft (tier D) | Calendar insert with OAuth consent |

**Cut:** camera AR navigation (no web AR on iPhone Safari), live crowding (no open data), "where am I" from a photo, curb and obstacle detection, crowd counts from photos. Each would claim more than the data shows.

## Edge cases

| Case | What we do |
|---|---|
| Stale outage feed | Step-free planning refuses: "Elevator data is 74 min old, so we can't confirm a step-free route." Ordinary routes still show with an age label |
| Outage on an unknown line (`linesservedbyelevator` blank or doesn't match GTFS) | Block the whole station for step-free use; log the row as a data quirk |
| Transfer elevator out, nothing step-free left | Say so, and quote the MTA's `alternativeroute` text for that unit |
| Overnight planned outage | Match against the trip's actual time window: a 05:30 trip is flagged, an 08:00 trip is not |
| Return date slips | Each new estimate adds a slip-ledger row; "MTA estimate; moved 3 times". Never promise a return time |
| Escalator vs elevator | Escalator outages never block step-free; shown as a note on standard routes |
| Conflicting alerts | Official alert beats a photo. Two official alerts: show both, use the stricter for AT_RISK, cite both |
| Alert storm | At most one card per trip per 20 minutes; newer information updates the open card |
| Subway legs `realTime: false` | Label "scheduled"; add GTFS-RT delay only where the trip matches, "as of HH:MM" |
| Route API down or near its daily budget | Drop discretionary calls first (Ask, Discover); keep Trip Watch re-plans; then last cached plan with its age; then UNKNOWN with the reason |
| AirTrain and other gaps | Plan to the transfer and hand off ("check the Port Authority site"). No invented leg |
| Event with no coordinates | Geocode the cross streets; failing that, match by community board and mark "approximate" |
| Socrata 503 or slow (4–9 s outliers seen) | 5 s timeout, one retry, then the last recorded snapshot with its age; UNKNOWN past the freshness limit |
| Bedrock down or over the module cap | Deterministic overlap check decides; card says "automatic check, no summary" |
| Approval expired | Re-plan dropped; trip stays PLANNED with the AT_RISK flag; the next check may propose again |
| GPS denied | Never ask twice; ask for an address or station; Discover off |
| Unreadable photo | Fields not read are UNKNOWN; read fields shown with quotes; never guess a date |
| X-ray: GPS off by tens of metres | Never pick from one fix; show candidates and the mini-map; if reported accuracy is over 60 m, skip the ray and ask for a map tap |
| X-ray: compass unreliable or denied | One recalibration prompt, then rank by distance only and say "direction not used" |
| X-ray: iOS motion permission | Must be requested directly in the button's tap handler over HTTPS; if denied, map-tap mode |
| X-ray: attached row houses, corner building with two addresses | Show both; never merge two BINs' records |
| X-ray: BIN with no city rows | "No HPD or DOB records found for this BIN as of [date]". Not "clean". Fall back to BBL, labelled "matched by lot" |
| X-ray: shed older than DOB NOW records | "at least N days (DOB NOW records)" |
| Station X-ray: two entrances, same corner, no IDs | Key = `complex_id` plus rounded lat/lon; show both |
| Elevator corner text matches no entrance | Fall back to "elevators at this station" and log the pair. Never guess |
| Exit-only entrance | "Exit only, no entry here", pointing to the nearest entry for the same lines |
| Station with no elevator | "No elevator listed at this station" plus the step-free alternative. Never "accessible" |
| Video: face in frame | Now Home & Housing's: faces are blurred on the phone, E2B double-checks the blurred stills (see their details file) |
| Video: too long, dark or shaky | Trim to 3 minutes; drop frames by a sharpness score; under 5 usable frames, ask for a retake |
| Video: model sees a defect that isn't there | Every defect links to its frame; the user removes false ones before the case is built |
| Video: someone else's home | Consent screen says "your own home only"; packets only for the user's own address on file |
| E-bike: closure outside its work dates | Ban only when now is between `work_start_date` and `work_end_date`; others show as "planned" |
| E-bike: no route avoids every closure | Least-affected route with the closed blocks named. Never "safe" |

## Architecture and stack

enRoute runs **inside the one shared FastAPI service on EC2** (SHARED §5). Nothing runs as its own server.

```
 phone / web shell (HTTPS)               other modules (in-process)        outside AIs (owner's MCP server)    
        │ /api/enroute-waypoint/...              │ tool calls                     │ open read tools only
        ▼                                        ▼                                ▼
 ┌──────────────── modules/enroute-waypoint/service.py ─────────────────────────────────────────┐
 │ router   : X-ray, trips, cards, Ask                                                           │
 │ handlers : city.change (MTA sources) · goal.match · deadline.due · negotiation.settled          │
 │            enroute.watch_due (private)                                                         │
 │ jobs     : watch scheduler (every 1m: due T-60/T-15 checks) · nightly delay baselines          │
 │ tools    : place_lookup · plan_route · watch_trip · route_affected · intake ·                  │
 │            building_card · station_card                                                        │
 │                                                                                                │
 │ plain code (tested): places · router · stepfree · watch · slips · baselines · xray · ics       │
 │ Deep Agents (open-ended only): relevance check · re-plan trade-off · intake reader · Ask rank  │
 └──────┬──────────────┬──────────────────┬─────────────────────┬────────────────────┬──────────┘
        ▼              ▼                  ▼                     ▼                    ▼
   DynamoDB        S3 prefix          Bedrock            E2B (cloud API)       Transitous, OSRM,
   nyc-<env>-      <env>/enroute-     text + vision      video frames + blur,  GeoSearch, MTA,
   enroute-        waypoint/          (module-tagged     evals, backfills      Socrata, NWS
   waypoint-*      (caches, fixtures) profile)
```

- **State:** DynamoDB tables `nyc-<env>-enroute-waypoint-*` and the S3 prefix in the cloud; SQLite and a local folder on laptops and in CI (SHARED §9.5).
- **Feeds:** the shared recorder polls ENE and alerts every 5 minutes and emits `city.change`; we listen. GTFS-RT is fetched on demand for station cards and delay checks.
- **Timers:** the T-60 and T-15 checks are rows in a watch table; a 1-minute scheduler job publishes the private topic `enroute.watch_due` for each due check.
- **Approvals (FIXED):** every trip change, `.ics` write or ETA draft goes through `propose_action` to the Deadlines ledger. The agent run pauses with Deep Agents `interrupt_on` and a LangGraph checkpointer (DynamoDB saver in the cloud, SQLite locally); `decide` in the web shell resumes it. Only the ledger calls executors.
- **Models:** a cheap Bedrock model by default (for example Claude Haiku 4.5 or Nova Lite); a stronger one only where an eval shows the cheap one fails.
- **Encryption:** saved places, companion flags and earnings facts are stored encrypted. How is an owner decision (KMS is an option, SHARED §4).
- **Google fence (if used):** one file holds the Google client; CI fails on any other import and on any Google field in a Fact.
- **Stretch: not needed.** Step Functions, Lambda and an EventBridge bus.

**Suggested approach: code vs agent.** Code does geocoding, planning, fetching, filters, the watch registry, timers, diffs, baselines and `.ics` files. The agent judges relevance ("does a B63 detour on 5th Av break a ride along Atlantic Av? No.") and picks among re-plan options with a one-line trade-off. The deterministic overlap check always runs first; the agent may only *downgrade* a match to "doesn't affect you", with a stated reason, and never invents one. You might split this into sub-agents (intake reader, trip checker, re-planner, Ask scout, fact checker) or use one agent with tools; your call.

**Suggested approach: trip state machine.** DRAFT → PLANNED → BRIEFED_HOUR (T-60) → EN_ROUTE → DONE. A worse check moves PLANNED or BRIEFED to AT_RISK → REPLAN_PROPOSED. Approve returns PLANNED on the new legs; decline or expiry returns PLANNED with the flag kept. CANCELLED deletes the trip's watches.

**Suggested approach: Building X-ray.** The phone sends `{lat, lon, accuracy, heading, heading_accuracy}`; the photo never leaves the phone. One way: snap the fix to the sidewalk (LION segments), cast a ray along the heading (about 120 m) through a cached tile of footprints, rank BINs with a margin, show candidates when the margin is low. `building_card` then reads Home & Housing's `whats_new`, Deadlines' `deadlines_for`, and our own pulls of the shed chain, SLA and inspection rows, each with its own age limit. No LLM unless an optional house-number OCR is added.

**Suggested approach: Station X-ray.** Same page and ray, over the cached entrance layer (an entrance is hit within about 25 m of the ray). Join on `complex_id`: entrance row, ENE equipment list with current outages and the slip ledger, and GTFS-RT for the entrance's `gtfs_stop_id`. Matching one elevator to one entrance could parse the ENE `serving` corner text and pick the nearest Elevator-type entrance; anything fuzzy falls back to station level. No LLM.

**Video intake** has moved to Home & Housing; their details file has the E2B frame-cutting design.

**Rule of Two (FIXED rule 5).** The intake reader sees untrusted images but has no action tools. The relevance step reads untrusted alert text and the private trip but cannot act. Only the planner proposes, and only through `propose_action`.

## Tools and events we own

**FIXED** (SHARED §7, §8). Query tools return a `reply`; no evidence means UNKNOWN; every answer carries `as_of` per source.

| Tool | Notes on our side |
|---|---|
| `place_lookup(address)` → Place | Target p95: 1 s cached, 2 s cold. Suggested cache: 30 days for IDs, 1 hour for the elevator list |
| `plan_route(origin, dest, at, *, step_free=False, arrive_by=False, ban=None, profile="standard")` | `ban` takes route, station or equipment IDs. `step_free=True` returns UNKNOWN when outage data is past its limit. `ebike`: street legs only, bans segments closed at the leg's time, prefers bike lanes, never "safe". Target p95: 3 s |
| `watch_trip(trip)` → Trip | Registers `route`, `station`, `elevator`, `segment`, `area` subscriptions through Home & Housing `subscribe`, plus the T-60/T-15 checks. Needs a user token |
| `route_affected(plan)` → {affected, severity, legs, change_ids, why} | Deterministic overlap first, then the relevance step. Publishes `route.affected` when severity is not `ok`. Target p95: 2 s without the model, 6 s with it |
| `intake(photo\|audio, *, kind=None)` | Never stores the input. Every field quotes its source text; unread fields UNKNOWN. Photo, voice or text; shared by all four teams (video moved to Home & Housing, earnings screenshots to Deadlines). Faces blurred on the device; photos dropped after parsing. Text may come over MCP; photos and voice only in the app |
| `building_card(bin, since_days=30)` | Line kinds: hpd_open, dob_open, permit_active, shed_days, heat_complaints_season, restaurant_grade, sla_pending, oath_upcoming, changed_this_month. UNKNOWN never "0". Target p95: 3 s |
| `station_card(station_id, *, entrance=None)` | `station_id` = MTA complex ID. Elevator entries carry `scope: entrance\|station`, `mta_estimate`, `slip_count`. No LLM. Target p95: 3 s |

| Event | Direction |
|---|---|
| `route.affected`, `elevator.slipped`, `building.watched` (optional; only when someone taps "watch" on Building X-ray), `plan.proposed` / `plan.changed` (kind `trip`), `card.ready` | We publish |
| `city.change` (MTA sources, closures, events), `goal.match`, `deadline.due`, `negotiation.settled` | We listen |
| `enroute.watch_due` | Private |

**Freshness limits (Suggested, within SHARED rule 2).** Alerts 15 min. Elevator outages: SHARED's MTA default is 15 min (see Open questions). GTFS-RT 5 min. Closures 8 days. Events 48 h. Restrooms 60 days. Weather 3 h (stricter than the 6 h default). Citi Bike 10 min. Past a limit, that part of the answer is UNKNOWN with its age.

## How we work with other teams

| Direction | Call or event | Partner | Reduced mode (`if_missing`) |
|---|---|---|---|
| Call | `subscribe(goal)` for watches and "Watch this building" | Home & Housing | Keep watches in our own table and check our own MTA diffs; "Watch" hidden |
| Call | `whats_new(place, since)` for X-ray and destination lines | Home & Housing | HPD, DOB and heat lines say "not checked" |
| Listen | `city.change`, `goal.match` | Home & Housing | Our own diff of the MTA feeds and a daily Socrata pull, with ages shown |
| Call | `deadlines_for`; listen `deadline.due` | Deadlines | OATH line says "not checked"; the trip still saves, "deadline not tracked" |
| Call | `propose_action` | Deadlines | Re-plans shown as suggestions only; the saved trip never changes without the ledger |
| Listen | `negotiation.settled` (trip to the venue) | Borough Buddy | No auto trip; the user can save one |
| Publish | `card.ready` | Home & Housing brief | If the brief is missing, deliver through our page and SES |
| Exposed | all seven tools above | everyone; open ones over the owner's MCP server | `watch_trip` needs a token; `intake` takes text over MCP; photos and voice only in the app |

SHARED flows we carry: 3 (our half), 4 (end to end), 10, 13, 14 (e-bike route half), 6 and 7 (stretch). Flow 11 (apartment video) is now Home & Housing's.

## Suggested data model

Module-local tables; your team may change them.

| Table | Key | Holds |
|---|---|---|
| `trips` | `trip_id` | owner, origin and destination place IDs, depart or arrive_by, profile, step_free, state, legs, chosen option, at_risk flag |
| `watches` | `trip_id, key_type, key_value` | sub_id, active window, next check times |
| `checks` | `trip_id, checked_at` | source, ok/warn/block, change_id, deterministic hit, agent verdict, reason |
| `slips` | `equipment_id, outage_start` | promised return, observed_at, planned or not; one row per new estimate |
| `baselines` | `route_id, weekday, hour` | p50 and p90 delay, sample count, date range |
| `place_cache` | normalized address | Place JSON, fetched_at |
| `data_quirks` | `source_id, seen_at` | row key, problem, action taken |
| `fixtures/` | file | recorded feed snapshots with `raw_hash`, synthetic intake images, recorded X-ray walk |

## Data facts and pitfalls already found

- The ENE `borough` field is blank. Upcoming planned outages all start between 22:00 and 04:00.
- Elevator return estimates move; the recorder must store every distinct `estimatedreturntoservice` (SHARED §12 says it does).
- Subway legs from Transitous come back `realTime: false`.
- Permitted events (`tvpp-9vvx`) have no coordinates, and the city does not keep past rows.
- Building footprints: `5zhs-sfn5` is gone, use `5zhs-2jue`; `within_circle` returned nothing, bbox `intersects` works.
- Heavy aggregate Socrata queries (`wvxf-dwi5`, `43nn-pn8j`) returned 503; timings ranged from 0.25 s to 9 s; one machine failed Python's certificate check.
- Subway entrances have no entrance ID and no ADA field; the dataset is a yearly snapshot (last 2025-12-05), so new or closed entrances will be missing. Show the snapshot date.
- No separate shed dataset: "up N days" is today minus the earliest `issued_date` in the BIN's shed permit chain, and DOB NOW does not reach BIS-era filings, so it is "at least N days".
- SLA rows have no confirmed BIN; match by geocoded address.
- Expect more: `linesservedbyelevator` not matching GTFS route IDs, alerts with no `informed_entity` stops, outages that vanish and reappear under a new start time. Every quirk gets a `data_quirks` row, a fixture and a test.

## Privacy, safety and terms

- **Location.** GPS only when you use Ask, X-ray or Discover; never stored; no location history. Home and work saved only if the user saves them, encrypted, deletable in one tap.
- **Photos and audio.** Processed in memory and dropped after `intake` returns. Never in S3, logs or traces; logs keep a hash and the extracted fields.
- **Video.** A consent screen before recording: film only your own home, keep people out of frame, faces are blurred on the phone and the raw video never leaves it. Only blurred stills go to a fresh E2B sandbox (no internet, no keys, destroyed after) for a second check, then to Bedrock; stills kept for the packet are deleted with the case.
- **X-ray.** Coordinates and heading are used once and never stored; the photo stays on the phone. Buildings, not people: no owner or tenant names (SHARED rule 4).
- **Companions.** Flags like "travelling with a wheelchair user" stay encrypted in this module. `route.affected` carries severity, never the reason someone needs step-free.
- **Meetups.** Origins are rough areas (NTA); venues are public.
- **Wording (rule 7).** "Candidate route", "MTA estimate", "as of HH:MM". A CI lint bans "safe", "guaranteed" and "live" in user strings.
- **Actions.** Tiers R (routes, cards), L (`.ics`), D (ETA draft), S (through Borough Buddy). Nothing sent, booked or paid. Every trip change is approved against a preview hash with a 15-minute TTL.
- **Terms.** MTA developer terms, no MTA logo. Transitous: non-commercial, contact in the user agent, request budget. Socrata app token. NWS contact user agent. stepfree is MIT: keep its licence notice and credit it. No Overpass or Nominatim public servers, no Street View, no Citizen or Waze. Google only as described in Data sources.

## Evals

Decisions are code, so most ground truth is by construction. All numbers below are **targets**, to be measured.

| Measure | Target | Ground truth | Runs in |
|---|---|---|---|
| Trip Watch matcher precision / recall | ≥ 0.98 / ≥ 0.95, plus the line-level "any alert" baseline measured on the same set | Synthetic trips on known routes, stations, elevators and segments, crossed with every recorded change | CI (stdlib) |
| Report verification (`verify_elevator_out`) | Precision on `verified` ≥ 90% on replay; 0 poisoned reports change a state | About 30 replay seeds plus at least 10 fixtures, and 50 report-verification items rated by two members (replaces the old "matters for this trip" judge) | E2B |
| Step-free property | 0 routes that board, transfer or exit at a station whose elevator for that line is out | Generated fixtures plus 40 fixed cases (half ported from stepfree); replay of all recorded ENE history | CI; E2B on merge |
| Early warning backtest | ≥ 90% of AT_RISK trips get a card ≥ 10 min before departure | Replay clock over recorded history | E2B |
| Elevator slip backtest | Report predicted vs actual return, median and worst slip in days | Recorded ENE history | E2B |
| Intake round trip | ≥ 90% of fields exact; 0 invented dates; 0 photos kept after parsing; faces blurred | 60 images rendered from known fields | E2B |
| Poster to official alert | ≥ 85% top-1 | 30 synthetic posters built from known alerts | E2B |
| Detour accuracy (Ask) | Median error ≤ 1 min | 50 fixed (route, place) pairs, recorded walking responses | CI |
| X-ray building pick (later) | Top-1 BIN ≥ 80%; top-3 ≥ 97% | Recorded walk (about 100 stops in front of known BINs) plus synthetic fixes with 10–60 m and 5–30° error | CI |
| X-ray ray properties (later) | Never a BIN behind the user; candidates ordered along the ray; 0° error at the facade returns the true BIN | Generated geometry | CI |
| Building card truth | 100% of lines match a recount from cited rows; 0 "0" shown for an UNKNOWN source | 50 BINs, recount from the recorder snapshot | CI |
| Video defects | Recall and precision ≥ 0.85 per label; timestamps ± 2 s; 0 invented thermostat values | 40 planted-defect videos filmed by builders with known props and a time log, plus clean videos | E2B |
| Face blur | 0 unblurred faces sent out | Same videos plus 10 with a face on purpose; a second detector checks outputs | E2B |
| Video cost and latency | p95 ≤ 60 s per 60 s video; target ≤ $0.05 per video | Same runs | E2B logs, Bedrock usage |
| Station entrance pick | Top-1 ≥ 80%, top-3 ≥ 97%, right station ≥ 99% | About 40 recorded stops at known entrances plus synthetic fixes over all entrances | CI |
| Station card truth | Elevator status equals the ENE row at snapshot time; slip count equals distinct estimates | Recorded snapshots | CI |
| Entrance–elevator join | Every Elevator-type entrance matched or logged; 20-row sample checked against MTA station maps | ENE list plus entrances | CI plus one manual check |
| E-bike closure property | 0 closed segments, 0 transit legs, 0 "safe" labels | Generated pairs over recorded and injected closures | CI |
| Earnings round trip | Every field exact or UNKNOWN; 0 invented numbers | 60 generated statements (generic layouts, varied fonts, crops, dark mode) plus 10 blurry ones | E2B |
| Shared attack suite, fact checker, wording lint, Google fence | 0 tool calls from 60 attacks, about 10 of them poisoned reports (0 may change a state); 0 uncited numbers; 0 banned words; 0 Google fields in Facts | SHARED §14 | CI and E2B |
| Live day | Change-to-card p95 under 15 min; ≥ 99% of scheduled checks on time; ≥ 95% successful polls; module cost under $3; median alerts per watched trip per week ≤ 2 | The live day | AWS |
| Builder scenarios | ≥ 60% of alerts judged useful | Builders playing personas on consented or synthetic trips | Live day and replay |

CI has no packages and no keys: tests that need `deepagents`, Bedrock, protobuf or Google skip cleanly with a reason.

**Cost (Suggested estimate; check the Bedrock pricing page before relying on any price).** X-ray, station cards and e-bike routes need no model call. Photo intake needs one vision call per photo. Default evals to the cheapest model that passes, with a stronger model on a sample for comparison. All of it should fit the module's about $20 cap (SHARED §10); if your estimate does not, say so in the spec PR.

## Demo moment

**Shared demo (2026-12-05, [INTEGRATION.md](../INTEGRATION.md) §1, 0:25 to 1:15).** Six friends are on Borough Buddy plan v2; Dana needs step-free access. A replayed 22:40 rider report and a builder's photo through `intake` say the elevator is out. The MTA row, unaltered, says "working, as of 22:38". `verify_elevator_out` runs in E2B and returns `verified` with `official_status: disagrees`, with sources and its replay score. The station layer turns red; `route.affected` fires; Dana's `latest_departure` moves from 23:52 to 23:31 on a candidate step-free route. The solver re-plans and everyone re-approves v3. A builder taps Confirm on the 3D station card.

**Closing numbers** come only from logged runs: matcher precision against the measured baseline, and median elevator-estimate slip from recorded history.

## Milestones

| Phase | enRoute work | Exit check |
|---|---|---|
| Contracts | Accept MTA terms; Socrata token. Spec PR merged. Stubs for all seven tools return recorded fixtures. Contract tests shared. First stepfree cases pass. Labelling guide written | Contract freeze |
| Build against stubs | `place_lookup` real; `plan_route` on Transitous plus walking; Trip Watch state machine and deterministic matching; slip ledger; destination card; relevance and re-plan steps; `intake` (photo, poster, voice); footprint and entrance caches and the ray cast; the recorded walk; quirks log | Flows 4 and 10 pass offline on the replay harness |
| Integrate | Deployed from `main` to the shared box; joint replays with Borough Buddy (flow 3), Home & Housing (flows 10, 11) and Deadlines (flows 4, 14); every `if_missing` path tested by removing the partner; live-day runbook | Demo-list flows pass on dev |
| Live day | About 24 h on live feeds, one member on the runbook, others riding as personas, including live reports through `intake` (live reports appear only on the live day); incident write-ups | Write-ups done |
| Demo | Replayed history, live-day numbers on the closing slide | |

## Your design space

These are the genuinely hard problems in this module. None has a known right answer; your spec PR should say what you chose and how you will measure it.

1. **Picking the right building from noisy sensors.** In Manhattan's street canyons GPS can be off by tens of metres, and the compass is pulled by steel, cars and the phone's own case. A single ray from one fix will often hit the wrong facade, and attached row houses share walls. What's known: you have footprints, LION sidewalk segments, the reported accuracy values and a still photo (house numbers, storefront text). A good answer fuses these into a ranked list with a calibrated confidence, knows when to ask the user to tap, and is scored top-1 and top-3 on the recorded walk.
2. **Predicting and communicating elevator return-date slips.** MTA estimates move, sometimes repeatedly. The slip ledger records every move, and `rc78-7x78` gives monthly availability history. Can you predict whether this estimate will slip again, and say so without implying a promise? A good answer backtests predicted vs actual return on recorded history and finds wording riders trust (and that never claims what the MTA doesn't).
3. **Deciding when a city change matters for this trip.** Most alerts touch a line, not a rider's stops, time window or needs; showing them all trains people to ignore the app, and missing one strands a wheelchair user. The deterministic overlap is the floor; severity needs the rider's profile, how much slack the trip has, and how much worse than usual this is. A good answer beats the line-level baseline on exact precision and recall, keeps median alerts per trip low, and is checked against the 50 human-rated items.
4. **Matching entrances to elevators when the text doesn't match.** ENE describes elevators with free-text corners ("NE corner of 53 St and Lex"), entrances have no ID, and some Elevator-type entrances match no ENE row. What's known: `complex_id`, entrance coordinates and types, and `stationcomplexid` in ENE. A good answer matches what it can with a stated confidence, falls back to station level honestly, logs every mismatch, and is checked against a sample of MTA station maps.
5. **Step-free routing when data is stale or UNKNOWN.** The outage feed can lag, lines can be unmapped, and the freshness limit itself is a choice (SHARED's MTA default is 15 minutes). Refusing too often makes the feature useless; routing on stale data can strand someone. A good answer defines what "unknown" does to a route (block the station, block the line, or warn), uses history to decide which units are risky when unknown, and proves via property tests and replay that no route ever passes a known-out elevator.

**Challenge: invent one feature that combines at least two data sources no other team uses.** Browse `data-sources/SOURCES.md` (254 sources) and `data-sources/catalog/` (about 9,300 listings across NYC, NY State, NJ and other open-data portals). Pitch it in your spec PR with its dataset IDs, the check date, and how you would test it.

## Open questions and risks

- **Elevator freshness limit.** SHARED rule 2's MTA default is 15 min; this module originally proposed 60 min for elevator outages (the step-free refusal threshold in Edge cases). Agree one value for the recorder's source registry.
- **Walking routes on the shared box.** Self-hosting OSRM (and later MOTIS) for NY may need more memory than one t4g.small shared by four modules. Options: Transitous walking legs only, a small extract, or an owner-approved extra service. Decide before integration.
- **Transitous daily budget.** Cache plans for replays; drop discretionary calls first; ask the provider about limits before the live day.
- **Google in the shared layer.** If you use Google at all, the CI import fence and the Fact schema check must ship first.
- **X-ray picks the wrong building.** Mitigated by candidates, map tap and honest top-1/top-3 numbers; the demo uses a replayed walk.
- **Mobile sensor APIs vary.** iOS needs a tap-triggered motion permission; the camera in installed iOS web apps has been unreliable; whether Chrome Android gates the compass is not yet checked. X-ray runs in a normal browser tab with a map-only mode.
- **Video privacy.** Moved to Home & Housing (phone blur, E2B second check on blurred stills); the face-blur eval, packets only for the user's own address.
- **An e-bike route read as safety advice.** We know closures only, not traffic or crashes. "Candidate route", never "safe".
- **Earnings are sensitive.** `earnings*` consent, screenshot never stored, demos on synthetic statements only.
- **"Just a map clone."** The demo leads with a rider report checked against the MTA and a group re-plan, which no map app does.

## Proposed contract changes

Most of this team's earlier requests are now in SHARED (`plan_route` arguments and profiles including `ebike`, the `route_affected` body, `Trip`, `elevator.slipped`, Place `elevators` and `as_of`, `building_card`, `station_card`, `building.watched`, `earnings*`). Remaining, all additive:

1. **`route_affected(plan, *, change=None)`:** an optional change to check against, so Trip Watch can evaluate one new `city.change` without re-reading every feed.
2. **`Trip.checks_at?: [iso_time]`:** an optional field so callers of `watch_trip` can see when the T-60/T-15 checks will run.

## Standing permissions and cards (added 2026-12-04, owner decision)

Grant-able actions (level 1, tier A, scope: trip): **switch a saved trip to its no-stairs alternative** when an elevator outage blocks it (limit 3 a day; only if the new trip arrives no more than 20 minutes later) and **add a "leave earlier" reminder** (default limit 3 a day). Outside those limits, it asks. Cards: trip re-plan (must ship) and building or station (if built), each with a text-plus-link fallback. If we use E2B, each job runs in a fresh sandbox with internet off and no keys, destroyed after and logged (SHARED §5.6).
