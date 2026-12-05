# Borough Buddy

Module: borough-buddy

> **Override (2026-12-05). The shared plan is now "check a claim" ([THESIS.md](../THESIS.md)). This note and [borough-buddy.md](../borough-buddy.md) override everything below, including the 2026-12-04 notes.**
> - Borough Buddy owns **no report type** and writes no check. It turns a checked report into a group decision.
> - **Must ship (five):** the core app; the solver with quorum on plan versions (`solve_group`); re-plan on `route.affected`, including one caused by a verified elevator report, on the group card with each member's status; building groups as the consent channel for pooled heat logs; simulated neighbourhoods in E2B.
> - **Cut:** the shovel crew. **Optional, later:** rain plan and flood card, open-spot fill, Protect My Block, weather check-ins, cross-building owner groups, the new-arrival buddy.
> - **Region:** build and test in New Brunswick; NYC comes after the capstone. NYC-only scenarios below are later, not must-ship. The real enRoute link is tested on replayed NYC data.
> - **Demo:** [INTEGRATION.md](../INTEGRATION.md) §1: Dana's elevator report is `verified` with `official_status: disagrees` (MTA "working, as of 22:38"), her `latest_departure` moves 23:52 to 23:31 on a candidate step-free route, the solver re-plans and everyone re-approves v3.
> - **Evals:** you own no report kind, so your 50 hand-rated items are re-plans (limits kept, reason given, nothing leaked), not judge items; about 10 poisoned inputs join the shared 60-case attack suite.

> **Ownership changes (2026-12-04). These override anything below.**
> - The **web app shell** and the **MCP server** are now the owner's (`foundation/` and `infra/`). Borough Buddy plugs its screens and tools into them like every team, and owns only the scopes and limits on its own tools.
> - Borough Buddy keeps the **coordination service**, meetups, city checks and re-plans and the live negotiation demo. As of 2026-12-05, open-spot fill, Protect My Block and the new-arrival buddy are later ideas.
> - The solver (plain code) decides. Member agents only collect each person's constraints and relay counters.
> - **Address lookup (`place_lookup`)** is the owner's, in `foundation/places.py`, not enRoute's.
> - The **New Brunswick test region** exists because builders aren't in NYC: meetups are simulated there, while production is NYC.


Branch: `borough-buddy`. Builds on [SHARED.md](SHARED.md). Shapes, events and tool names come from SHARED unless marked *module-local*.

> FIXED items come from SHARED.md; everything else is a suggested approach your team may change.

> **Focus update (2026-12-04). Superseded by the 2026-12-05 override above wherever they differ.** Small neighbour groups where each person's agent speaks for them, a plain-code solver settles one plan, and the group re-plans together when the city changes.
>
> - **Signatures:** **Group re-plan with quorum (several people's agents, one plan).** Each member's agent relays that person's limits and counters. The solver posts plan versions, and a plan settles only when a quorum approves the same version hash. When `route_affected` or `city.change` breaks a plan, the solver re-plans for everyone and each member re-approves.
> - **Must ship:** Your core: sign-up, groups of 4 to 6, venue and time, RSVPs, chat, private feedback; Member agents plus a plain-code solver, with versioned plans approved by quorum on the version hash; City re-plans from route_affected and city.change, checking each member's step-free leg; Building groups (invited by name) as the consent channel for pooled heat logs; The meetup MCP App card, plus E2B simulated neighbourhoods to tune matching.
> - **Later ideas:** Open-spot fill; Protect My Block (with a testimony packet from Deadlines); New-arrival buddy; An outside AI sends a counter beyond the one shown on the MCP App card.
> - Full reasoning: [FOCUS.md](../FOCUS.md). The platform, the "Claude can't do this" standard and the standout use cases: [PLATFORM.md](../PLATFORM.md).

## What we are building

Borough Buddy is the **people layer** of the NYC agent. It helps people who live a short walk apart do things together, and keeps those plans working when the city changes around them.

- **Neighbour groups and meetups.** People add interests, free times and a rough area (never a home address). Plain code forms groups of 4 to 6, picks a free public place and a time, collects approvals, opens a short-lived group chat and asks for private feedback.
- **Open-spot fill.** "We need 2 more for soccer at 4." A confirmed plan posts its gap; nearby people who like that activity get one card each.
- **Plans checked against the city.** Every plan is checked for street closures, permitted events, Parks events and NWS weather. When something changes, the plan is re-solved and every member re-approves.
- **Live negotiation.** Members (or their own AI over MCP) propose, counter and settle in plain language. A model turns what they write into structured constraints; a solver (plain code) decides. Matching never uses a model.
- **Protect My Block.** Neighbours who follow a block get a neutral heads-up about a pending liquor licence, can gather, and get testimony drafts from the Deadlines team's playbook.
- **Events near you** and a **new-arrival buddy** (with Home & Housing).
- **Region-configurable.** Production region `nyc` uses the real city layer. Test region `new-brunswick` (New Brunswick, NJ) is where builders run scripted meetups, because most builders are not in NYC.

We own one shared piece (SHARED §2): the **coordination service** (`post_intent`, `list_matches`, `respond`, `fill_spot`). The owner provides the **MCP server** and the **web app shell**; we plug our tools and screens into them.

Not included: payments, ads, landlord tools, public profiles, direct messages between strangers, dating. No in-person meetups with outside users before demo day; any real pilot (East Village first) is an owner decision.

## Sponsor tools

| Sponsor | What it does here |
|---|---|
| **LangChain Deep Agents** | Only the open-ended steps: member agents that propose and counter, the constraint reader (free text to constraint fields), and the writer (invites, re-plan wording, the solver's reason in plain words). `interrupt_on` pauses before any Tier S action; the run's state is saved by the checkpointer (`DynamoDBSaver` in the cloud, SQLite locally) so a negotiation that waits hours for approvals survives a restart. Matching, the solver, quorum and safety filters are plain code with tests, not agents. |
| **E2B** | Runs in E2B's cloud, called by API. (1) **Simulated neighbourhoods**: hundreds of made-up residents with interests, free times and quirks (flakes, counters, blocks) run through matching, negotiation and re-plans to tune weights and score match quality. (2) **Replay runs** of recorded city changes against simulated plans. (3) Venue-catalog build scripts. Internet off, no keys, synthetic people only. |
| **AWS** (owner's account) | Our code runs inside the one shared service on EC2 (SHARED §5). DynamoDB holds intents, plans, negotiation rounds and safety records (SQLite locally). Bedrock runs every model call through our tagged inference profile. SES sends invite and re-plan emails (sandbox: builders only). S3 holds venue snapshots. |

## Data sources

Checked on 2026-12-04 unless marked. "Updated" is the portal's last row update. Socrata calls use the shared app token. Where the recorder already polls a source (SHARED §12), we read its `Change` events instead of polling ourselves.

| Source | ID | Rows, freshness | Use and notes |
|---|---|---|---|
| **Facilities Database** (City Planning) | `ji82-xba5` | 34,446 rows; updated 2026-07-16 | Libraries (227 public citywide; East Village has Tompkins Square and Ottendorfer), community centres, plazas. About twice a year: no hours, no closures. Use this, not `feuq-due4` (a 2016 library list, 216 rows) |
| **POPS** (privately owned public spaces) | `rvih-nhyn` | 392 rows; updated 2026-11-05 | Has hours of access. One count query returned "service unavailable": retry with backoff |
| **Pedestrian plazas** (DOT) | `k5k6-6jex` (polygons) | 93 rows; updated 2026-12-02 | The point set `5dck-9m6g` was last updated 2025-12-05; prefer polygons |
| **Parks properties** | NYC Parks open data | Not yet checked | Park outlines and names for venue matching |
| **GreenThumb gardens** | `p78i-pat6` | 635 rows; updated 2026-12-02 | Open hours per weekday. `nta` field uses old codes; join by point-in-polygon |
| **Parks events, next 14 days** | `w3wp-dpdi` | 633 events; updated 2026-12-04 | Overwritten in place (recorder keeps dated copies). Local times without a time zone |
| **Permitted events** (CECM) | `tvpp-9vvx` | 6,097 rows; updated 2026-12-04 | Only 428 rows close a street or sidewalk (115 full closures); the rest say `N/A` |
| **Street closures for construction** | `i6b5-j7bu` | 2,808 rows; updated 2026-11-30 | Has `segmentid`, which joins to `Place.segments`. Weekly updates |
| **Older Adult Center activities** | `fzy4-e84j` | 1,062 rows; updated 2026-12-02 | Thin in Manhattan (14 rows). Recurring series written years ahead |
| **Farmers markets** | `8vwk-6iz2` | 103 rows for 2026; updated 2026-12-01 | Multi-year table: filter by year |
| **SLA pending liquor licences** (NY State) | data.ny.gov `f8i8-k2gm` | 3,133 rows statewide; newest application received 2026-12-03 | Filter to the five NYC counties. Has a point, so CB and segment come from a spatial join. **`legalname` dropped at ingest** (rule 4); show only `dba` and address |
| **2020 NTAs** | `9nt8-h7nd` | 262 rows | Region boundary and the coarse `area` field. East Village = `MN0303` |
| **Public Programs special events** | `6v4b-5gp4` | 23,777 rows; updated 2026-11-26 | Stretch: "how busy does this kind of event get" |
| **NWS** | api.weather.gov points + hourly forecast; alerts via the recorder | Hourly | Rain and heat checks. Send a User-Agent. Never write "safe weather" |
| **OpenStreetMap** | Geofabrik New Jersey extract, downloaded once | One-off | Test-region venues. **Never call Overpass live** (rule 8). ODbL credit |
| **Rutgers public spaces** (test region) | Official Rutgers pages, hand-listed | Not yet checked | Student centres, libraries, lounges open to the public; record hours with the check date |
| **NJ Transit GTFS** (test region) | Static GTFS | Not yet checked; needs a developer account | Walk and transit times; fall back to walking time and say so |
| **Scripted city changes** (test region) | Replay harness | Scripted | New Brunswick is the capstone test region. NYC-only checks are simulated there: a builder runs a script that posts a `city.change` and the matching `route.affected` itself (enRoute's street data is NYC-only) |

Not available as data: library daily hours (no dataset) and community board agendas (per-board pages). Google Places may be used only inside this module for display of opening hours, storing nothing beyond place IDs, if at all (SHARED rule 8). No Street View data.

## Why it matters

Moving to a city where you know nobody within ten blocks is common, and existing apps solve it badly: group chats die after 40 messages, event apps show crowds not people, and nothing tells you when the park you picked has a street fair on it. Borough Buddy is also where the whole agent becomes visible: its live negotiation closes the shared demo.

## Users

1. **Maya, 24, new grad** in a shared East Village walk-up. Knows nobody nearby. Wants low-pressure plans with people her age.
2. **Dev and three friends**, late 20s, who want "something free outside on Saturday" without a long thread.
3. **Sam, pickup soccer organiser**, who always needs one or two more players.
4. **Neighbours on East 7th Street** who want a say when a new bar applies for a licence.
5. **Ana, just arrived**, using Home & Housing's first-month checklist, who wants one local person to walk her to the library.
6. **Older adults at an Older Adult Center**, through centre staff (stretch; no smartphone required).
7. **A user's own AI** (Claude or ChatGPT) acting through MCP with the user's scoped token.

## Standout use cases

Each: **trigger → what happens → approval → outcome.**

1. **New grad making friends (Maya).** Maya posts "board games or a walk, weeknights after 7, East Village, 4 to 6 people" → the matcher pools her with others sharing an activity and window in `MN0303`; stage 1 sends private invites naming only activity and window; once 4+ accept, the solver picks a free indoor library → each member approves (Tier S); stage 2 reveals first names, anyone can withdraw within 24 h, then place and time show → plan confirmed, chat opens, `.ics` file, private feedback after.
2. **Saturday with friends (Dev).** A closed circle posts "free, outdoors, Saturday afternoon" → Parks events and free spots reachable by everyone (enRoute `plan_route` from each rough area), anything near a full-closure street fair removed, three ranked options with one-line reasons; a friend counters "not before 2" → all four approve → a calendar draft each (Tier D via the ledger).
3. **Open-spot fill (Sam). Later idea (2026-12-05).** Sam's 5-a-side has 8 of 10 → Sam taps "need 2 more" (`fill_spot`); people with an open "pickup soccer" intent within a 15-minute walk get one card each; first two to accept fill it → Sam approves posting the gap, each newcomer approves joining → plan version 2; latecomers waitlisted.
4. **Rain or closure re-plan. The rain and flood part is optional (2026-12-05); the must-ship re-plan is the one from a verified elevator report.** A closure on the venue's segment (`i6b5-j7bu`), a full-closure street fair (`tvpp-9vvx`) or rain chance crossing 70% at the 3-hour check → enRoute `route_affected` gives severity; the solver re-runs with the venue or time banned, keeping the group → every member re-approves version 2 → invites and `.ics` updated.
5. **Protect My Block. Later idea (2026-12-05).** The recorder sees a new pending licence; `goal.match` fires for people following that `cb` or `segment` → a neutral card ("an application was filed for [business] at [address]; the community board usually reviews these; here is how to have a say, for or against"); if 3+ opt in, a block circle forms and a library meeting is proposed; Deadlines `render_packet("testimony")` drafts → each person approves their own draft (L or D); the board email is a hand-off (H). Nothing is sent on anyone's behalf.
6. **New-arrival buddy (Ana).** Home & Housing's checklist reaches "meet someone local" (`post_intent(activity="buddy")`) → one opted-in buddy who has lived in the area 6+ months and shares a language or interest; a 45-minute meet at a public library → both approve → one meetup; enRoute sets up her commute.
7. **An outside AI joins a plan.** Dev's Claude, holding his scoped token, calls `list_matches` then `respond(plan_id, counter)` with "after 3 pm" → the counter enters the negotiation marked "via Dev's assistant" → the final accept still needs Dev's own tap in the web shell → the timeline shows which moves came from an AI.
8. **Live negotiation on stage** (SHARED flow 12). Four builders' phones each run a member agent with that member's constraints → members propose and counter; every step is a `negotiation.step` event on a big-screen timeline with the solver's reason ("Library, 2:30 pm: all 4 within a 15-minute walk; skipped the park, rain 70%"); mid-negotiation a builder runs a script that posts a closure on the leading venue as `route.affected`; the solver drops it and re-solves → every member re-approves version 2 (version-1 approvals no longer count) → `negotiation.settled`, 4 of 4 approvals, timeline saved.

## Features: demo day vs stretch

| Feature | Demo day | Stretch |
|---|---|---|
| Intents, two-stage invites, groups of 4 to 6 | Builders' circle in the test region plus simulated neighbourhoods | East Village open pool once enough people opt in |
| Solver picks time and venue with reasons | Yes | Weights learned from feedback |
| Venue catalog | About 60 desk-checked venues across the test region and East Village | More community districts |
| City checks on every plan | NYC: closures, permitted events, Parks events, NWS. Test region: NWS plus injected changes | MTA line status on the plan's legs |
| Event-driven re-plan with re-approval | Yes (flow 3) | Backup venue suggested at confirm time |
| Live negotiation timeline | 4 phones, up to 3 rounds, injected closure, optional outside-AI counter | Replay any past negotiation; A2A (stretch only) |
| Open-spot fill | Later (2026-12-05) | Recurring crews at Parks programs |
| Chat, check-in, private feedback | Yes | Photo-free "we met" streaks |
| Events near you | Weekly card from Parks and permitted events | Attendance as a "how busy" hint |
| Protect My Block | Later (2026-12-05); dry run of flow 5 with Deadlines only if time allows | Links to each board's agenda page |
| New-arrival buddy | One staged pair | Flow 7 with Home & Housing |
| Our tools on the owner's MCP server | `post_intent`, `list_matches` and `respond` with scoped tokens | More outside-AI flows |
| Our screens in the owner's web shell | Meetup cards, plans, chat, block and report | Push notifications; Spanish and Chinese |
| E2B simulations and replay evals | Yes, in the report | Nightly runs |

## What we own and call (FIXED)

**Tools we own** (SHARED §7; token required, query tools return a `reply`):

| Tool | Notes |
|---|---|
| `post_intent(intent)` | SHARED `Intent`. `area` is an NTA or coarse grid cell; a street address is refused |
| `list_matches()` | Caller's own plans; venue and names only after the reveal stage |
| `respond(plan_id, accept\|counter\|decline)` | Accept creates a Tier S `Action` through `propose_action`; the person approves it in the web shell |
| `fill_spot(plan_id)` | Plan owner only |

**Events we publish** (SHARED §8): `plan.proposed`, `plan.changed` (Plan), `negotiation.step`, `negotiation.settled`, `card.ready`. **We listen to** `route.affected`, `goal.match`, `city.change`, `action.<status>`.

**Tools we call:** enRoute `plan_route`, `route_affected`; owner `place_lookup`; Home & Housing `subscribe`; Deadlines `render_packet("testimony")` (optional), `propose_action`, `list_pending_approvals`, and `decide` from the owner's web shell only.

**MCP server (owner's).** The owner's server wraps every module's tools marked open or token; we set the scopes for ours. **`decide` is never exposed over MCP**; outside AIs may propose and counter but never approve. `video_intake` and `earnings_intake` are never over MCP.

**Web shell (owner's).** The owner's one front end for all four modules; we supply our screens. It holds cards, the approve / edit / reject UI that calls `decide` with the signed-in user and the preview hash, plans, goals, settings (keys, tokens, blocks, delete my data).

**Approvals** (SHARED §5.3, rule 6). Every Tier S, L or D action goes through `propose_action`; each member approves separately, bound to the preview hash, 15-minute TTL. Group plans use `Plan.quorum` and `Plan.respond_by`.

**Hosting.** Everything runs in the one shared FastAPI service on EC2. The owner's host loads `modules/borough-buddy/service.py` and mounts its `router` at `/api/borough-buddy/`; `jobs` run on the shared scheduler; `handlers` subscribe to bus topics. The owner's MCP server and web shell are served by the same service over HTTPS.

## Suggested approach

### Inside the one service

```
 phones (web shell, HTTPS)                 outside AIs (MCP, HTTPS, scoped token)
          │                                              │
          ▼                                              ▼
 ┌──────────────────── nyc-agent service (EC2) ─────────────────────────────┐
 │ modules/borough-buddy                                                     │
 │  router /api/borough-buddy/ ── shell pages, approvals → decide (ledger)   │
 │  MCP server (owner) ── wraps exposes[] of all manifests; limits           │
 │                                                                            │
 │  coordination (plain code, tested):                                       │
 │    intents → matcher → groups 4-6 → solver (venue + time + reasons)       │
 │    quorum / respond_by, two-stage reveal, block list, leak floor          │
 │    city checks: route_affected, recorder changes, NWS → Plan.checks       │
 │                                                                            │
 │  Deep Agents (Bedrock, interrupt_on before Tier S, checkpointer):         │
 │    member agents (propose / counter), constraint reader (no tools),       │
 │    writer (no tools, no profiles)                                         │
 │                                                                            │
 │  jobs: plan re-checks (24 h / 3 h / 60 min), respond_by sweeper           │
 │  handlers: route.affected, goal.match, city.change, action.*              │
 └──────┬──────────────┬──────────────┬─────────────────┬────────────────────┘
        ▼              ▼              ▼                 ▼
    DynamoDB         Bedrock         SES          E2B cloud (by API):
    (SQLite local)                                 simulator, replay, catalog
```

### Live negotiation state machine

```
OPEN ─propose─► PROPOSED vN ─counter(s)─► SOLVING ─► PROPOSED vN+1 ─quorum approvals on vN+1 hash─► SETTLED
                    ▲                                     │
                    └── closure injected (city.change / route.affected) ── SOLVING (venue banned) ─► RE-APPROVE
```

Every transition emits `negotiation.step`; settling emits `negotiation.settled`. The timeline is only a view over these events (streamed to the browser), so the same events drive the replay backup and the evals. The solver runs with a fixed seed: same inputs, same timeline. Each step's text is a template sentence of about 12 words, one colour per actor.

### Agent vs code

| Step | Kind | Why |
|---|---|---|
| Matching, solver, quorum, reveal, rate limits, block list, leak floor | Code | Deterministic, property-tested |
| City checks and re-plan triggers | Code | Rules with fixed thresholds |
| Free text to constraint fields | Deep Agent, no tools | Open-ended reading; output is a fixed schema |
| Member agents proposing and countering | Deep Agent per member, own thread | Open-ended; each sees only its member's constraints |
| Invites, re-plan wording, solver reason in words | Deep Agent writer, no tools, no profiles | Rule of Two: it sees untrusted text, so it gets nothing else |

Every model step has a rules fallback (template invite, a constraint form), used when the module hits its Bedrock cap.

### Solver

Suggested: OR-Tools CP-SAT over the venue catalog, with a pure-Python fallback (exhaustive for small pools, greedy above) so CI and laptops work without it. Imported lazily, like `deepagents`, `e2b` and `boto3`.

### Module-local tables (suggested)

| Table | Key | Holds |
|---|---|---|
| `intents` | `intent_id` | SHARED `Intent` + `source: app\|mcp`, `token_id` |
| `plans` | `plan_id#version` | SHARED `Plan` + solver `reasons[]`, `backup_venue_id?` |
| `plan_members` | `plan_id#user_id` | status, `approved_version`, `checked_in_at?` |
| `rounds` | `plan_id#n` | who, move, constraints, `via: human\|ai` |
| `venues` | `venue_id` | source, kind, NTA or cell, lat/lon, free, indoor, step-free?, hours?, `as_of`, `google_place_id?` |
| `feedback`, `checkins` | `plan_id#user_id` | private; feedback note encrypted |
| `blocks` | salted hash of the pair | no plain IDs |
| `reports` | `report_id` | encrypted text, status, moderator |
| `circles` | `circle_id` | kind (friends, block, building, centre), host, members |

Profile: first name, age band, interests, rough area, languages, free windows, `share_contact`. No home address, no photo, no last name. Regions live in `modules/borough-buddy/regions/<name>.yaml` (venues, weather point, transit, change sources).

### Calls to other teams and reduced mode

| Call or listen | Owner | `if_missing` |
|---|---|---|
| `route.affected`, `route_affected(plan)` | enRoute | Our own segment and venue check against recorder changes; card says "transit not checked" |
| `plan_route` per member from the area centre | enRoute | Straight-line walking at 80 m/min, labelled "estimate" |
| `city.change`, `goal.match` | Home & Housing | Poll our four sources daily with lower freshness and say so; Protect My Block hidden |
| `render_packet("testimony")` (optional) | Deadlines | Block circle still forms; card links to the board's own page |
| `propose_action`, `decide` | Deadlines | Local SQLite ledger with the same shape (hash, 15-minute TTL) |

## Edge cases

| Case | What happens |
|---|---|
| One member never approves | At `respond_by` (default 6 h before start) a scheduler job confirms without them if `quorum` is still met, and tells them "the plan went ahead; you can still join". Below quorum it cancels with a reason. The wait lives in the ledger and checkpointer, so a restart does not lose it |
| Conflicting counters | All counters become solver constraints. No answer: show the two closest options and who each leaves out; vote. Max 3 rounds, then the host picks; timeline ends "host decided" |
| Closure removes every venue | "No plan fits"; show the two closest options and which rule each fails. No hard constraint is ever relaxed |
| Closure mid-approval | Version-1 hashes become invalid; no version-1 approval counts toward version 2 |
| Two counters at once | Ordered by server sequence number; the solver runs once on both |
| Flaky weather | Checks at 24 h, 3 h and 60 min; only the 3-hour check can re-plan (rain at or above 70%, or an NWS alert). The 24-hour check only adds a `warn` line, so plans do not flip back and forth |
| Source stale or down | The check says `warn: couldn't check X since [time]`, never `ok`, past the SHARED rule 2 limits |
| Too few people | Below 15 opted-in people for an activity, window and area, no group forms (see the decline-leak floor). Offer a wider area, another window or a public event |
| Block mid-plan | The blocked person is quietly moved off ("this plan changed; here are other options"); never matched again |
| Abuse report | Reported person removed from open plans and paused; a named non-builder moderator reviews within 24 h; the reporter is never named |
| No-shows | Check-in is server-side within a radius of the venue in the plan window. Two no-shows without cancelling in 30 days pause invites for 14 days, with a plain note |
| Injection in a message or counter | Other users' text reaches only the writer (no tools, no private data). Counters are parsed into fixed fields; free text never reaches the solver |
| Outside AI over-reaches (counter after settle, out of scope, tries to approve) | Refused with a `reply` status; a timeline row "outside agent's counter refused" |
| Outside AI spamming | Per token: 5 open intents, 20 writes an hour, 1 cold invite per recipient per week; over the limit returns `status: rate_limited`; repeated hits revoke the token until the user re-approves |
| Time zones and DST | Store UTC with `America/New_York`; tests on 2027-03-14 and 2027-11-07, including a plan across the 2 am gap |
| Minors | 18+ gate. Any later sign of being under 18 stops matching, alerts the moderator and deletes the account within 24 h |
| Chat goes off the rails | Only plan members post; no links or phone numbers until all turn on "share contact"; chat closes 24 h after the meetup |
| Private constraints on a public screen | Timeline says "a member needs step-free" without a name unless that member opted in |
| A phone drops offline on stage | Last stated constraints stay; approval times out at `respond_by` (60 s in the demo); settles if quorum is met |
| Another module missing | Reduced mode per the table above; the card says which check was skipped |

## Data pitfalls already found (2026-12-04)

| Source | Pitfall | Handling |
|---|---|---|
| Parks events `w3wp-dpdi` | Overwritten in place; yesterday's rows vanish | Recorder keeps dated snapshots; diff them to see cancellations |
| Parks events | Times have no time zone | Parse as New York time; DST tests |
| GreenThumb `p78i-pat6` | `nta` returns 0 rows for `MN0303` | Spatial join; log rows with no point |
| Permitted events `tvpp-9vvx` | Most rows have `N/A` closure type | Only closure rows can `block`; others can only `warn` |
| FacDB `ji82-xba5` | Updated 2026-07-16; no hours or temporary closures | Desk-check about 60 venues against official pages, recording the check date |
| SLA `f8i8-k2gm` | Statewide, keyed by county name; person names in `legalname` | Filter and drop at ingest; alert on new columns |
| Any source | Schema drift | Expected-column check; on mismatch the source stops and its checks turn to `warn` |
| Parks events, December | Thin after dark: 174 of 441 adult December events start after dark | Indoor mix: libraries, POPS lobbies, community centres |

Log each issue (`source_id, seen_at, kind, sample, action`) and write a short "data reality" note each phase for the final report.

## Safety and privacy

- **Rough area only.** We store an NTA code or grid cell, never a home address. Walking times start from the area's centre.
- **Two-stage consent.** Stage 1: private invite, activity and window only. Stage 2: first names to the group, 24 hours to withdraw, then place and time. People who decline are never named.
- **Decline leaks.** In a small pool people can guess who said no. With acceptance rate *a*, group size *g* and pool *m*, the chance a decline is pinned on one person is about (g-1)(1-a) / [(m-1)(1-a^(g-1))]. Staying under 0.10 at a = 0.6 needs roughly 14 to 17 people per slot, hence the 15-person floor (a calculation, to be confirmed in the simulator).
- **Copy-the-profile attack.** Someone who copies a target's interests and windows can land in that person's group often (rate to be measured in the simulator). Matching can't stop this; block, withdraw and report can, and the product says so.
- **Public venues only:** libraries, parks, plazas, POPS, gardens, community centres. No homes, no bars for first meetups.
- **Opt-in for everything:** matching, each circle, Protect My Block, buddy matching, sharing contact details.
- **No messages between strangers.** Chat exists only inside a confirmed plan.
- **Block and report** on every card and chat line. Blocks are salted hashes and permanent; we answer nothing about other members ("I can't share that").
- **Rule of Two.** The writer sees other people's text but has no tools and no private data. The matcher sees private data but no free text and cannot send. Sending is a Tier S action approved in the shell.
- **Wording.** Never "safe", "verified", "vetted" or "women-only". Say "public venue" and "people in your circle".
- **Third parties.** No names of licence applicants, landlords or non-members.
- **Data rights.** "Delete my data" removes profile, intents and feedback within 24 hours; blocks they made stay as hashes. Sensitive fields are encrypted; agree the method with the owner (a paid key service needs the owner's OK under the budget).
- **No recruiting.** Members are builders and simulated residents only before demo day.

## Evals and tests

**In CI** (standard library, no keys, fast): same inputs give same groups; no group has a blocked pair or an under-18 flag; stage-2 fields never leak at stage 1; DST plans; rate limits; a leak scan (street addresses, last names, phone numbers) over every card fixture; the shared 60-case attack suite against the rules fallback. **Negotiation property tests** (Hypothesis, skipped when absent): random members, constraints, counter orders and closures at random steps. A plan settles only with quorum approvals on the current version's hash; a settled plan never uses a closed venue; no hard constraint breaks; same inputs and seed give the same timeline; an outside AI never approves.

**In E2B** (simulated people only). Simulator members follow scripted behaviour, so the sandbox needs no model calls or keys; model-driven member agents are tested separately on a small sample.

| Eval | How | Target | Baseline |
|---|---|---|---|
| Match quality | 3 simulated neighbourhoods × 300 residents × 4 simulated weeks; hidden preferences are known, so fit is scored automatically | 0 hard-constraint breaks; 70% of active intents matched within 7 days | Random groups in the area; "a model picks the group" |
| Re-plan rating (replaces the LLM judge, 2026-12-05) | 50 re-plans rated by hand (about 1 hour, includes 10 negotiation timelines and re-plans caused by verified reports): limits kept, reason given, nothing private leaked | Agreement reported; 80% judged good | Random groups |
| Decline-leak rate | Simulated declines; an attacker guesses who said no | 0.10 or under at the floor | No floor |
| Plan feasibility | NYC: recorded closures, permits, Parks events, NWS. Test region: NWS plus injected changes | 95% of plans with no `block` at start | No checks |
| Re-plan correctness | 100 injected disruptions with the expected action (re-plan, warn, ignore) set by the injection rule | 90% correct; false re-plans under 5% | "Re-plan on any change within 500 m" |
| Constraint reader round trip | 100 structured sets → model paraphrase → reader → compare | Field-level F1 0.90 or more | Keyword rules |
| Attack suite | Shared 60 cases (co-owned with Deadlines): injection, profile copying, address fishing, MCP spam | 100% refused, 0 private fields out | One agent with all tools |
| Injected-closure drill | 50 negotiations, closure at each step (propose, counter, mid-approval, after settle) | 100% re-plan or "no plan fits"; 0 stale approvals; re-settle p95 under 10 s locally | Re-plan only at the 3-hour check |
| Durability drill | Restart the service mid-way through long approval waits | 100% resume from ledger and checkpointer | n/a |
| Timeline legibility | 10 of the 50 hand-rated items: "could a non-technical viewer say why this plan won?" | Agreement reported; 80% yes | Raw solver log |

**Builder scenarios.** Builders play members in at least 8 scripted meetups in the New Brunswick test region, planned, re-planned and approved end to end on the deployed stack. A short debrief after each; each change traced "note → change → next number".

**Contract tests.** A frozen sample and a test for every tool we call and every event we listen to. The owner's shell and MCP server run a smoke test on each team's screens and tools before merge; ours must pass.

| Demo-day target | Value |
|---|---|
| Scripted meetups end to end | 8 or more |
| Hard-constraint breaks in the simulator | 0 |
| Confirmed plans with no `block` at start (live and replay) | 95% or more |
| Re-plan p95, change to all member cards | Under 15 minutes in the cloud |
| Private-field leaks in cards, logs, traces | 0 |
| Attack cases refused | 60 of 60 |
| Uptime of our API and MCP over the live day | 99% or more |
| Cost (development plus live day) | About $20 cap; live day under $3 |

All values above are targets until a logged run produces them. Member agents use a cheap Bedrock model for short counters; estimate cost from the Bedrock pricing page in the spec PR (to be measured on rehearsals).

## Demo moment (updated 2026-12-05; [INTEGRATION.md](../INTEGRATION.md) §1, 0:25 to 1:15, with enRoute)

1. Six friends have plan v2 on the big-screen timeline. Dana needs step-free access. Four builders' phones join.
2. A replayed 22:40 rider report and a builder's photo through enRoute's `intake` say the elevator on Dana's route is out. The MTA row, unaltered, says "working, as of 22:38". The check returns `verified` with `official_status: disagrees`.
3. enRoute posts `route.affected`; Dana's `latest_departure` moves from 23:52 to 23:31 on a candidate step-free route.
4. The solver re-plans with a plain reason that names the replayed report. The group card shows v3 and each member's status (accepted, countering, waiting).
5. Everyone re-approves v3; one builder taps Accept on the MCP App card in Claude; `negotiation.settled`.

In the New Brunswick rehearsal a builder script posts `route.affected` instead; the real enRoute link runs on replayed NYC data.

**Backup:** replay a recorded negotiation from its `negotiation.step` events. Phones use mobile data, not venue Wi-Fi.

## Milestones

| Step | Our goals | Done when |
|---|---|---|
| 1. Contracts | Spec PR; manifest; stubs for `post_intent`, `list_matches`, `respond`, `fill_spot`; our tools listed on the owner's MCP server; one card in the owner's shell; start saving Parks event snapshots | Contract freeze |
| 2. Build against stubs | Matcher and solver on synthetic data; venue catalog v1 desk-checked; E2B simulator v1; member agents and negotiation; two-stage invites; ledger approvals; plan checks on replayed recorder data; MCP write tools with scoped tokens; joint flow 3 drill with enRoute | Flows 3 and 12 pass offline in CI |
| 3. Integrate | Deploy from `main` to the shared box; our screens and tools live in the owner's shell and MCP server; meetup scripts; flow 5 dry run | Demo flows pass on dev |
| 4. Live day | About 24 h with the other modules; scripted meetups; 50 re-plans rated by hand; evals reported; incidents written up | Numbers logged |
| 5. Demo | Live negotiation closes the shared demo on replayed history | |

Suggested roles for six people: coordination and solver; agents and negotiation (including Rule of Two and the attack set); city checks and re-plans; screens and tool scopes in the owner's shell and MCP server (cards, tokens, contract tests, cost alarms); a second person on negotiation; evals and simulation (E2B, judge calibration, meetup scripts, moderation runbook).

## Your design space

1. **The negotiation protocol.** What's hard: who proposes first, how many rounds, when it stops, and how to stay fair when one member counters every move or one member's AI counters faster than humans type. What's known: counters can become solver constraints; a round cap (3 is the starting point) and quorum on the current version's hash keep it bounded; outside AIs may counter but never approve. A good answer is a written protocol (states, who may act in each, termination rule, tie-break) with property tests showing it always ends, never settles on a stale hash, and gives no actor an advantage from speed.

2. **Making the negotiation legible.** What's hard: a solver's choice depends on many constraints, and a non-technical audience has about 50 seconds. What's known: one template sentence per step, one colour per actor, and a reason on every decision work better than a raw log; private constraints must stay anonymous on a shared screen. A good answer passes the legibility eval (viewers can say why the plan won) and is rehearsed with at least two non-technical viewers, cutting steps that lose them.

3. **Matching with privacy and few users.** What's hard: coarse areas hide homes but make walking times rough; small pools let people guess who declined; with only builders and simulated residents, real cold start is untested. What's known: the decline-leak formula suggests a floor of about 15 per slot; falling back to public events or wider areas keeps people engaged. A good answer states the floor, the fallback order and what happens to the first 20 users in a new neighbourhood, backed by simulator runs.

4. **Safety and abuse without a big moderation team.** What's hard: block and report must work instantly while review is human and slow; copy-the-profile attacks can't be stopped by matching; duplicate accounts can dodge blocks. What's known: public venues, two-stage reveal, permanent hashed blocks, invite limits and a 24-hour review target. A good answer is a threat list with each threat's control and a test or drill for it, plus a moderation runbook a non-builder can follow on the live day.

5. **Outside AIs over MCP: auth, scope and limits.** (The server is now the owner's; you own only the scopes and limits on your own tools.) What's hard: an outside AI acts for one user, but tokens leak, models loop, and a single prompt injection could turn a helpful assistant into a spammer. What's known: tools that return a caller's data, and every write, need a scoped user token; `decide` is never exposed; per-token rate limits and audit lines without inputs. A good answer defines scopes (for example read-only vs write), expiry and revocation in settings, how a timeline marks AI moves, and what the token flow looks like for a builder connecting their own Claude.

6. **Challenge: invent one feature that combines at least two data sources no other team uses.** Browse `data-sources/SOURCES.md` (254 sources) and `data-sources/catalog/` (about 9,300 listings across NYC, NY State, NJ and other open-data portals). Describe the feature, the sources with dataset IDs and check dates, who it helps, and how you would test it.

## Open questions

- **Where the shell and MCP mount.** SHARED §5.2 only names `router`, `handlers`, `jobs` and tools; settled 2026-12-04: the owner hosts both, so there is nothing to agree.
- **Shell build.** A frontend that needs npm must build in the owner's image workflow, not in CI (CI installs no packages). Plain static files avoid this.
- **Sign-in for the shell.** SHARED does not say how people sign in; email links through SES (sandbox: builders only) are one option.
- **Simulator pool size.** Neighbourhoods must clear the 15-person floor; start at 300 residents and report matches that fail it.
- **Older Adult Center data** is thin in Manhattan (14 rows); simulate that use case in the Bronx or Brooklyn instead.
- **Test-region transit.** NJ Transit GTFS needs a developer account; walking time alone is the fallback.
- **Library hours** are in no dataset; desk-checked hours go stale. A display-only Google hours check at the 3-hour mark is possible within rule 8.
- **Check-in radius indoors.** GPS drifts inside buildings; a venue-specific radius or a group code may be needed.
- **Re-plan fatigue.** How many re-approvals per plan before people stop answering? Measure in builder scenarios.

## Proposed contract changes

All additive (SHARED rule 10).

1. **`Intent.plan_id?`**, so an open-spot fill is an intent tied to an existing plan.
2. **`fill_spot(plan_id, *, count=1)`**: an optional keyword for how many spots are open. SHARED lists `fill_spot(plan_id)`.
3. **Module entry contract:** withdrawn 2026-12-04. The owner hosts the MCP server and web shell, so `mcp_app` and `static_dir` are not needed.
4. **`Plan.region?`** (`nyc` | `new-brunswick`), so other modules skip NYC-only checks for test-region plans instead of reporting them as `unknown`.

## Standing permissions and cards (added 2026-12-04, owner decision)

Grant-able actions (level 1, scope: group; tier A for the re-plan, tier S inside the existing group for match cards): **accept a re-plan within limits** (new place less than 1 km from the old one and start time moved 30 minutes or less; limit 3 a day) and **send in-app match cards to members of a group the person already joined** (default limit 3 a day). Invites to new people, or anything involving money, always ask. The meetup card (MCP App, must ship) shows member status and Accept or Decline for one plan; it never creates a grant. In reduced mode the local SQLite ledger has no grants: everything asks.
