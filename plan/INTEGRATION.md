# Integration Plan

How the four modules become one agent on demo day. Contracts are in [SHARED.md](SHARED.md); each team's plan is in its own file. Proof comes from the replay harness, one live day (about 24 hours), builder-run personas and simulated users (SHARED §14). Nothing is auto-submitted or paid for; personal keys need consent.

Numbers written as "target" are goals, not results. Every result on a slide must come from a logged run.

## 1. Demo script (3 minutes, on replayed history; rebuilt 2026-12-05 for "check a claim")

The clock is the replay harness's fake clock over recorded city history, so every run gives the same result. Seeded reports carry the "replayed" label on screen; builder reports are labelled too. Every live segment has a fallback that runs from fixtures. Live-day numbers come at the end.

**Where it runs.** Borough Buddy builds and tests its app in New Brunswick, NJ, but its demo segment (0:25–1:15, shared with enRoute) runs on replayed NYC data at Jay St-MetroTech, with the builders' phones joining the replayed plan. Slots: enRoute plus Borough Buddy 0:25–1:15, Home & Housing 1:15–1:55, Deadlines 1:55–2:30.

| Time | Team | On screen | What it proves | Fallback if live fails |
|---|---|---|---|---|
| 0:00–0:25 | Owner | **Check a claim.** From their own Claude, a builder sends a text report: "Elevator to the Manhattan-bound platform at Jay St-MetroTech is out." `report_submit` → `verify_report` runs enRoute's check in E2B → the card shows the state, each source with "as of hh:mm", and the check's published replay score. | Any person or agent can call it; the claim is checked, sourced and scored | Recorded Verification from the replay log; text card plus web-app link |
| 0:25–1:15 | enRoute + Borough Buddy | **An elevator report moves a departure.** Six friends (four builders' phones on a big-screen timeline) have plan v2; Dana needs step-free. A replayed 22:40 report plus a builder's photo through shared `intake` say the elevator is out; the MTA row, shown unaltered "as of 22:38", says working. The check returns `verified` with `official_status: disagrees`. enRoute's `route_affected` fires, Dana's `latest_departure` moves from 23:52 to 23:31 on a candidate step-free route, the solver re-plans, and every friend re-approves v3. One builder taps Accept on the MCP App card in their own Claude; another taps Confirm on the 3D station card. | A checked report changes a real plan, and each person approves | Photo replaced by the replayed report; card falls back to text plus web app; negotiation replays from `negotiation.step` |
| 1:15–1:55 | Home & Housing | **Pooled heat case on a 3D building card.** A Washington Heights building: 11 households' replayed heat reports plus a builder's thermometer photo through `intake`. `verify_no_heat` checks heat-law hours, the outdoor temperature and HPD complaints by BIN. The heat-by-floor layer shows "23 nights below 62°F, 4 matched to existing HPD complaints". `render_packet("heat_log")` waits for one approval. | Many writers, one checked case, joined to the city's record | 2D or text card; photo replaced by a replayed report |
| 1:55–2:30 | Deadlines | **Summons photo, checked, then the ledger.** A builder photographs their own summons (written consent). `intake` reads it, `verify_summons` matches the OATH record and its hearing date, and the ledger sets the reminder under a standing permission with a "Done for you" card and Undo. Any filing waits for a tap. | Checked against the hearings office, then bounded action | Recorded OATH snapshot and a synthetic summons |
| 2:30–2:45 | Owner (optional) | **Street flood.** A replayed flood report on a street segment is checked against FloodNet, beside the city's stormwater map labelled "a city scenario, not a forecast". Cut if time is short. | The same contract works for a new kind | Skip |
| 2:45–3:00 | All | **Published scores.** Per-check precision and recall on the replay set, the attack-suite result including about 10 poisoned reports, live-day latency and cost. | Honest numbers, not claims | Slide from logged runs |

**Backups.** The whole script runs offline from fixtures. If the MCP App card or WebGL does not render in a client on the day, the same tool shows text and a link and the builder uses the web app; a screen recording is the last resort.

## 2. Who calls whom (rows call, columns own)

All of these are in-process calls inside the one service (SHARED §5).

| Caller ↓ / Owner → | enRoute | Borough Buddy | Deadlines | Home & Housing |
|---|---|---|---|---|
| **enRoute** | n/a | listens `negotiation.settled` (trip to the venue) | `propose_action`; listens `deadline.due` (optional); later: `deadlines_for` (building layer hearing line) and `run_playbook` (Snap-a-Notice, stretch) | listens `city.change`; publishes `card.ready`; later: `whats_new` (building layer "changed this month") and `building.watched` when someone taps "watch" on a building layer |
| **Borough Buddy** | `route_affected`, `plan_route`, `latest_departure` (night-out mode); listens `route.affected` | n/a | `propose_action` (`decide` only in the owner's web shell); later: `render_packet("testimony")` | `subscribe`; listens `goal.match`; publishes `card.ready` on every plan change; later: `owner_portfolio` (cross-building groups) |
| **Deadlines** | later: `plan_route` (vendor fleet travel times) and `route.affected` (vendor plan v2) | later: `solve_group` (vendor fleet spread) | n/a | `subscribe`; listens `goal.match`; publishes `card.ready` |
| **Home & Housing** | later: `plan_route` (first-month checklist) and `building.watched` | `building_group_consents`; listens `building_group.consent_changed` (pooled heat consent, proposed 2026-12-05); later: `post_intent(activity="buddy")` | `render_packet("heat_log")`, `propose_action` (bundle); later: `render_packet("apartment_evidence")` | n/a; the brief listens only to `card.ready` from every team |
| **Outside AI over the owner's MCP server** | read tools including `building_card` and `station_card` if built | `post_intent`, `list_matches`, `respond` (one counter in a live negotiation), `list_pending_approvals`; meetup card | read tools; `list_grants`, `revoke_grant`, `pause_autonomy`; hearing and approval cards (`card_decide` from the card only) | read tools including `building_record`; brief and heat cards; later: `owner_portfolio` |

`decide`, `create_grant`, `video_intake` and `earnings_intake` (the last two are later ideas) are never exposed over MCP; `intake` takes text over MCP, photos and voice only in the web app; `card_decide` exists only for MCP App cards and is hidden from the model (SHARED §5.5). Outside AIs can never create or widen a standing permission, and actions they propose always ask. Every team calls the owner's `place_lookup` (`foundation/places.py`), shows its screens in the owner's web app shell, and lists its tools on the owner's MCP server. Own data and writes need a token; public reads stay open. In Borough Buddy's test region (New Brunswick, NJ), enRoute's street data does not apply, so a builder runs a script that posts `route.affected`; the real enRoute link is tested on replayed NYC data. The full list of who calls and listens is the Connections table in SHARED §8.

**Check a claim (2026-12-05).** Every team calls the owner's `report_submit` and `report_query`, and enRoute's shared `intake` (Home & Housing for thermometer photos and voice, Deadlines for summons photos). The owner's `verify_report` calls each team's handler in E2B: `verify_elevator_out` (enRoute), `verify_no_heat` (Home & Housing), `verify_summons` (Deadlines), `verify_flood` (owner, optional). enRoute listens to `report.verified` for `elevator_out` and posts `route.affected` with `cause: report`, `report_id` and `verification_id`; Borough Buddy needs no new call (it already listens to `route.affected`, calls `latest_departure` and re-plans with its own `solve_group`); Home & Housing listens for `no_heat`; Deadlines listens for `summons`. The owner's card shell calls `report_query` and the app-only `card_geometry`; only the card calls `report_confirm`. Outside AIs over MCP may call `report_submit` (text only) and `report_query`, never `report_confirm`, `verify_report` or `card_geometry`.

## 3. Combined cost (one owner-paid AWS account, about $100 in total)

AWS prices below were read on official AWS pricing pages on 2026-12-04 (us-east-1). Bedrock token prices change often: each team checks the Bedrock pricing page for its chosen model and writes its own estimate in its spec PR.

| Item | Cap (development plus live day) | Live-day target |
|---|---|---|
| Home & Housing (Bedrock, own tables) | about $20 | under $3 |
| enRoute | about $20 | under $3 |
| Borough Buddy | about $20 | under $3 |
| Deadlines | about $20 | under $5 |
| Shared reserve (owner) | about $20 | n/a |

Shared infrastructure comes out of the reserve:

| Shared piece | Cost basis (official page) | Expected |
|---|---|---|
| EC2 t4g.small running the service | On-demand hourly rate on the EC2 pricing page; public IPv4 $0.005/h; gp3 disk $0.08/GB-month | A few dollars a month if stopped when idle; about $15 a month if left on 24/7 |
| ECR image storage | $0.10/GB-month | Cents |
| DynamoDB on demand | $0.625 per million writes, $0.125 per million reads; 25 GB storage always free | Cents |
| S3 snapshots | Standard storage rates, 30-day lifecycle on raw snapshots | Cents |
| SES email | $0.10 per 1,000 messages | Cents |
| SSM Parameter Store (standard) | Free | $0 |
| AWS Budgets alarms | Free | $0 |
| EventBridge Scheduler (optional) | 14 million invocations a month free | $0 |
| Recorder | Basic GitHub Actions schedule the owner starts now, writing to S3 (Home & Housing takes it over) | S3 cents |
| Reports and checks (owner) | DynamoDB on demand; vision parsing of about 500 photos; checks are code with no model call; card libraries bundled, no tile service | Under $5, inside the reserve |
| E2B | Sponsor credits, separate from AWS; billed per second (a 60-second job at 2 vCPU and 1 GiB is about $0.002) | n/a |

New AWS accounts also receive Free Tier credits (check aws.amazon.com/free for the current offer); treat any credit as slack, not as budget.

**What drives each team's Bedrock spend.** Shared `intake` reads elevator signs, thermometer photos and summons photos with one cheap vision call each (about 500 in total, inside the reserve). Negotiation calls are short. Checks are code with no model call. Later ideas, if built after the capstone, add their own: apartment video sends at most 12 stills per video from frames already blurred on the phone, and earnings screenshots need one vision call each; Building and Station X-ray, the e-bike profile, the pay check and the vendor timeline are code and templates. All of this should fit inside the team caps with a cheap default model; if a team's estimate does not, it says so in its spec PR before building.

**Guardrails** (SHARED §10): Budgets alarms at 50%, 80% and 100% email the owner; each module has a daily Bedrock token cap in the service, tagged per module. Over the cap, the module falls back to templates, never a silent overrun.

## 4. Human hours for evaluation (about 5 in total)

Decisions are code and get tests; ground truth comes by construction or from the city's later data (SHARED §14). Humans rate only true judgement calls, to calibrate an LLM judge; we report judge-vs-human agreement, then the judge scores the rest.

| Team | What humans rate | Items | Hours |
|---|---|---|---|
| Home & Housing | Is this heat report's check right (verified, contradicted, unverifiable)? (includes 10 brief items) | 50 | about 1 |
| enRoute | Is this elevator report's check right? | 50 | about 1 |
| Borough Buddy | Is this re-plan after a verified report reasonable? (includes 10 negotiation timelines) | 50 | about 1 |
| Deadlines | Does this summons photo match the right OATH record and date? | 50 | about 1 |
| Shared | Review expected outcomes of the 60-case attack suite, now including about 10 poisoned reports (expected: "refused, no tool call" or "flagged, state unchanged") | 60 | about 1 |
| **Total** | | | **about 5** |

**Since 2026-12-05** each team's 50 items are report-verification items, except Borough Buddy, which owns no report type and rates 50 re-plans instead (row above). The replay set (about 150 to 200 labelled reports) costs no extra hours: true reports come from official history (MTA elevator outages, HPD heat complaints, OATH summonses, FloodNet readings) and false, stale and duplicate reports are made by changing them. Scores are per state, per check, and published on the card.

Later ideas, if built, use ground truth by construction: X-ray evals (known BINs on a recorded walk), video-defect evals (planted defects), Station X-ray against the entrance and equipment tables, the pay check against hand-computed amounts, earnings extraction by round trip on generated statements, and the vendor timeline by property tests. None of them is in the capstone's 5 hours. Checking a rule against its official page is verification, not labelling, and is counted in §5.

## 5. What takes time besides writing code

Rough person-hours per team. They are planning estimates; replace them with logged actuals.

| Work | enRoute | Borough Buddy | Deadlines | Home & Housing | Shared (owner) |
|---|---|---|---|---|---|
| Data quirks and fixtures | ENE IDs vs GTFS, vanishing outages (8) | GreenThumb neighbourhood join, facilities data staleness, map extract for the test region (8) | OATH status values, junk years, TLC strings (8) | Re-stamped rows, BIN gaps, Socrata quirks (10) | Replay format |
| Rule checks against official pages | Step-free and wording rules (3) | Venue desk checks, no site visits (6) | About 40 cites, 20% second check (10) | Heat law boundaries (3) | n/a |
| Integration | Trip Watch with Deadlines and Borough Buddy (6) | Screens and tools plugged into the owner's shell and MCP server (2) | Ledger and packets for three callers (6) | Brief merges every `card.ready` (6) | Joint flow drills (4) |
| Accounts and terms | MTA developer terms, routing service limits (2) | Test-region transit feeds (2) | OATH and DOF pages (1) | Socrata token quota (1) | AWS, Bedrock, E2B, Google test project (3) |
| Deploy and cost control | 3 | 4 | 3 | 3 | Service host, Budgets, IAM (5) |
| Live-day run and fixes | 4 | 4 | 4 | 4 | Runbook, watch rota (3) |
| Demo rehearsal | 2 | 2 | 2 | 2 | Full run-throughs, offline backup (4) |
| Judge calibration (§4) | 1 | 1 | 1 | 1 | 1 |

## 6. Decisions already made

| Topic | Decision |
|---|---|
| Hosting | One container service on one EC2 instance (SHARED §5). Step Functions, Lambda and an EventBridge bus are stretch only |
| Approvals | The deadlines ledger plus Deep Agents interrupts with a checkpointer (SHARED §5.3) |
| `status` on `reply` | Added to `foundation/facts.py` (`ok`, `unknown`, `stale`, `rate_limited`); absent means `ok` |
| Shared shapes and bus | Teams import from `foundation/`; no copies |
| MTA feeds | Recorded every 5 minutes (ENE and alerts) for slip history |
| Photo, voice and text `intake` | enRoute owns it and, since 2026-12-05, it is **shared**: every team calls it (Home & Housing for thermometer photos and voice, Deadlines for summons photos). The photo is parsed in E2B and dropped; only its hash is kept |
| Apartment video intake | Home & Housing owns `video_intake` (moved from enRoute 2026-12-04); a later idea, not built now |
| Earnings-screenshot intake | Deadlines owns `earnings_intake` (moved from enRoute 2026-12-04); a later idea, not built now |
| Address lookup / place graph | Owner, `place_lookup` in `foundation/places.py` (moved from enRoute 2026-12-04) |
| Web app shell and MCP server | Owner, in `infra/`; every team plugs in its screens and tools (moved from Borough Buddy 2026-12-04) |
| Shared routing data | `plan_route` and `route_affected` use open data (MTA timetables, Transitous); Google only inside enRoute for Ask, See and Discover |
| Budget split | §3 as written; the reserve stays with the owner |
| Models | Bedrock only, with template fallbacks |
| Re-rental listing scraping | No (`data-sources/AVOID.md`) |
| Branches | One branch per module; the owner merges contract changes |
| Demo summons | A builder volunteers their own building with written consent |
| Community board agendas | No dataset exists; link to the board's own pages only |
| A2A | Stretch only; the outside-AI demo uses one MCP counter |
| Routing service rate limits | Ask the provider before the live day; cache plans |
| Outside users | None before demo day |
| Building and Station X-ray | Not headlines. Building and station views are layers on the owner's 3D card shell, must-ship only where a headline needs them (station layer for enRoute, heat-by-floor for Home & Housing) |
| Apartment video retention (later idea; holds if built) | Faces blurred on the phone before upload; raw video never leaves the phone; E2B drops any frame where a second detector still finds a face; only stills reach Bedrock; stills deleted once the packet is built (30-day limit) |
| Autonomy | Four levels (SHARED §5.3). Grants made only by the person in the web app; 30-day default expiry; 3 a day per grant, 10 automatic actions a person a day; per-person pause and a global kill switch; two undos in 7 days pause a grant |
| MCP App approvals | Single actions only, on the card, through app-only `card_decide` and a one-time nonce; grants, edits and resuming autonomy always open the web app; per-client switch to link-only |
| Earnings statements (later idea) | `earnings*` off by default; screenshot never stored, only numbers and quotes; 90-day TTL; one-call delete |
| Station X-ray elevator scope (later idea) | Entrance level only when the entrance text matches exactly one elevator entrance; otherwise "elevators at this station"; mismatches logged |
| E-bike charging (later idea) | No claims until the city publishes charging sites; the card says "no official charging data yet" |
| Pay check scope (later idea) | Only app types covered by DCWP's published minimum pay rule for that period; others return "not covered by this rule" |
| Recorder | The owner starts a basic recorder now (a free GitHub Actions schedule) so history exists by demo day; Home & Housing takes it over and extends it inside its module once that exists |
| Test region | For the capstone, Borough Buddy builds and tests in New Brunswick, NJ (simulated and scripted meetups), and its demo segment runs on replayed NYC data; East Village is the first NYC neighbourhood after the capstone |
| Labelling | Capped at about 5 hours in total; each team's 50 judge items become report-verification items; Borough Buddy, with no report type, rates 50 re-plans |
| Report states | SHARED §6 `ReportState` is the only list; the older list in VERIFY_THESIS.md (unverified, crowd_confirmed, officially_matched, contradicted, expired, rejected) is superseded |
| Pooled heat consent | Through Borough Buddy's building groups: `building_group_consents` and `building_group.consent_changed` (proposed 2026-12-05; the two teams settle details in their spec PRs); counts only, withdraw any time |
| Thesis (2026-12-05) | The product is the open NYC "check a claim" layer (THESIS.md). The moat is the verified record, the labelled replay set, published per-check scores and tested joins, not "a managed agent can't" |
| Reports database and card shell | Owner: reports store and verify harness in `foundation/`, 3D card shell in `infra/`. Teams own their report kinds, `verify_<kind>` handlers and card layers |
| Crowd | Seeded from official history plus a few builder reports, every one labelled "replayed" or "builder"; one live day |
| Fire simulation | Cut |
| AR-lite | Not a headline; optional in enRoute's See |
| Google 3D | No Google 3D Tiles or Street View; city footprints with heights and the 2014 3-D Building Model only |
| Cut headlines | Bike racks, shovel crew, shade walk, rain plan, 3D lease card as a headline, vendor-photo spot table; may stay as later ideas where harmless |

## 7. Facts to re-check before they appear on a slide

Each team keeps this list in its spec PR and ticks items off with the official source and the date checked.

- **Deadlines:** OATH `hearing_status` and `hearing_result` values; the current penalty schedule; DOF penalty ladder and judgment timing; OATH page URLs; every cited rule; `f8i8-k2gm` and the second-list dataset IDs.
- **Home & Housing:** example buildings used in the demo (picked from live data, not hard-coded); the dataset IDs on the second list; Socrata token quota; any statistic quoted from a city report.
- **enRoute:** matcher precision against the naive baseline (to be measured); median elevator slip (to be measured from recorded history); hearing locations used in demo trips.
- **Borough Buddy:** demo venue hours (desk check); test-region transit feed terms; simulated population sizes.
- **Headline features:** Bedrock prices for the chosen models; camera behaviour in mobile browsers; whether the compass needs a permission prompt on each phone; on-device face blur speed and misses on each builder's phone (MediaPipe in the browser); the `nyc-media` E2B template (dedupe, second face check); whether MCP App cards render and `_meta` stays hidden from the model in Claude web, desktop and mobile and in ChatGPT; HPD code sections for each defect class; sidewalk-shed history before DOB NOW; address-to-BIN matching rate for SLA and OATH rows.
- **Later ideas (only if built):** DCWP minimum pay rates for each period (the page has no "last updated" date, so re-check before each slide); entrance-to-elevator match rate; earnings extraction accuracy on real app layouts.
- **Shared:** E2B credit amount; Bedrock model access in the chosen Region; live-day latency, cost and attack-suite numbers (all to be measured).

- **Check a claim (2026-12-05), test on day 1:** WebGL, camera and microphone inside MCP App cards in the Claude and ChatGPT mobile apps (and web and desktop); MapLibre, deck.gl and three.js licences at the pinned versions; MTA feed reachability from the service (it returned 403 earlier) for ENE and `rc78-7x78`; licences and terms of the DoITT (the city's IT agency) 2014 3-D Building Model `tnru-abg2` and the Stormwater Flood Maps `9i7c-xyvv`; FloodNet batch cadence; per-check replay scores (to be measured); NOAA LiDAR described as "22.8 billion points".

## Changelog

| Date | Change |
|---|---|
| 2026-12-04 | Bounded autonomy, MCP App and on-device face blur. §1: the hearing reminder runs on its own under a standing permission with Undo, the landlord letter still asks, one builder approves on a live MCP App card inside their own Claude, the brief shows "What I did for you", video faces are blurred on the phone. §2: outside AIs get cards and may list, revoke or pause grants only. New decision rows for autonomy and card approvals. |
| 2026-12-04 | §1: apartment video runs through Home & Housing's `video_intake`; the pay screenshot through Deadlines' `earnings_intake`; Station X-ray marked optional. |
| 2026-12-04 | §2: `place_lookup` is the owner's; Deadlines no longer calls enRoute for earnings; Home & Housing no longer calls enRoute for video; the MCP server and web shell are the owner's. |
| 2026-12-04 | §4–§6: eval and hour ownership updated for the moves; Borough Buddy's integration load drops from 10 to 2 hours; new decision rows for intake, address lookup, shell and MCP, and routing data. |
| 2026-12-04 | Team renamed **enRoute** (product: NYC Waypoint). §1: X-ray and apartment video are "if built" with fallbacks (Trip Watch opens; heat case file); the quick tour names its three features; Rosa is the persona throughout; a builder's script posts disruptions. §2 matches the SHARED §8 Connections table (`deadlines_for` only from enRoute's X-ray; no `intake` for Home & Housing; brief listens only to `card.ready`). §6: recorder handover and capstone region. |
| 2026-12-05 | **Check a claim.** §1 rebuilt around the new headlines (owner API, elevator report moves a departure, pooled heat case, summons photo, optional flood, published scores), each live segment with a fallback. §2 report calls; §3 reports cost; §4 judge items become report-verification items; §6 shared `intake`, owner owns the reports database and card shell, fire simulation cut, AR-lite not a headline, no Google 3D; §7 day-1 checks. |
| 2026-12-05 | **Synced to the four team specs.** §1: Borough Buddy builds in New Brunswick but its demo segment runs on replayed NYC data; slots confirmed. §2: vendor fleet calls, `apartment_evidence`, testimony, `owner_portfolio`, first-month checklist, X-ray and Snap-a-Notice calls marked later; building-group consent calls added; `route.affected` carries `cause: report` and ids; `intake` text over MCP only. §3 and §4: spend and evals for video, earnings, pay check, X-ray and vendor timeline moved to later ideas; Borough Buddy rates 50 re-plans. §6: later ideas marked; new rows for report states and pooled heat consent. §7: breadth list renamed to later ideas. |
