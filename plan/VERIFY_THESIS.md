# Verify: THESIS.md

Adversarial review, 2026-12-05. Reviews THESIS.md against SHARED.md, INTEGRATION.md, FOCUS.md, the four team specs, the scenario deck content, and outside sources. Nothing in those files was edited.

## Verdict first

**Fix, don't replace.** The core idea holds: a shared, checked, sourced record that many people write to is something one person's agent does not have. The thesis is wrong in four places.

1. **It overstates the moat.** Managed Agents memory stores can already be shared across agents with concurrent writes.
2. **It promises a crowd we cannot produce.** Builders aren't in NYC and Borough Buddy runs in New Brunswick.
3. **It contradicts the frozen rules.** The empty card CSP, intake ownership, the five labelling hours and FOCUS.md's 2026-12-05 headline changes all conflict with it.
4. **Its weakest headlines duplicate existing NYC projects.** These are the shade walk, the shovel crew, AR-lite and the vendor spot table.

**The strongest version in one sentence:** an open NYC "check a claim" layer, where any person or agent submits a report by photo, voice or text about a building, station or street, a sandbox checks it against official city data and its history, and the result is shared with its sources, a state and a published replay score, then shown on one 3D card that others can confirm or contradict.

The crowd is shown honestly. Reports are seeded from official history, which gives free labels, plus a small set of builder reports. "Crowd-confirmed" is only claimed in replay.

## 1. Claims table

Checked 2026-12-05.

| # | Claim in THESIS.md | Status | Source | Note |
|---|---|---|---|---|
| 1 | Managed Agents run in a cloud sandbox | CONFIRMED | https://platform.claude.com/docs/en/managed-agents/overview | "an Anthropic-managed cloud sandbox, or a self-hosted sandbox". In beta (header `managed-agents-2026-04-01`). Also available in beta on Amazon Bedrock, our sponsor. |
| 2 | Managed Agents keep memory between runs | CONFIRMED, and stronger than the thesis says | https://claude.com/blog/claude-managed-agents-memory (dated 2026-04-23) | "Stores can be shared across multiple agents with different access scopes" and "Multiple agents can work concurrently against the same store without overwriting each other." So the thesis line "each person's agent has its own memory, it cannot see the 40 other people" is false as written. See Attack A. |
| 3 | Managed Agents run on a schedule | CONFIRMED | overview page | "Recurring agent runs on a cron schedule through scheduled deployments". |
| 4 | Managed Agents connect to MCP servers | CONFIRMED | overview page | "MCP servers: Connect to external tool providers". |
| 5 | Official ext-apps examples include a three.js server | CONFIRMED | https://github.com/modelcontextprotocol/ext-apps/tree/main/examples | `threejs-server`, one of 26 examples. |
| 6 | Official examples include a CesiumJS globe | CONFIRMED | https://github.com/modelcontextprotocol/ext-apps/tree/main/examples/map-server | "Interactive 3D globe viewer using CesiumJS with OpenStreetMap tiles". Its CSP allows OSM and the Cesium CDN, which our rule 12 forbids. |
| 7 | "WebGL in a card is proven" | PARTLY | as 5 and 6 | Proven in the reference examples. Not checked in the Claude or ChatGPT hosts on phones. Treat it as a day-1 spike, not a fact. |
| 8 | Tile and script domains must be declared in `_meta.ui.csp` | CONFIRMED | https://raw.githubusercontent.com/modelcontextprotocol/ext-apps/main/specification/2026-01-26/apps.mdx | `connectDomains` covers fetch, XHR and WebSocket. `resourceDomains` covers scripts, images, fonts and media. Empty means none. Hosts "MAY further restrict but MUST NOT allow undeclared domains". |
| 9 | Camera and microphone are optional permissions hosts may refuse | CONFIRMED | same spec | Fields `camera`, `microphone`, `geolocation`, `clipboardWrite`. "Hosts MAY honor these" and "Apps SHOULD NOT assume permissions are granted". |
| 10 | App-only tools are hidden from the model | CONFIRMED | same spec | `visibility: ["app"]`: the "Host MUST NOT include tools in the agent's tool list". We use this for card geometry in §4. |
| 11 | iOS Safari has no WebXR `immersive-ar` | CONFIRMED | https://webkit.org/b/208988 (last modified 2026-04-01) | The bug is closed because WebXR shipped on visionOS. Comments say "WebXR has only been integrated into VisionOS, not iOS", and later comments still report no iOS support. Apple forum thread 767133 was not re-read. |
| 12 | NIST warns inaccurate FDS predictions "could lead to erroneous conclusions with regard to fire safety" | CONFIRMED | https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication1018-5.pdf | Quote is exact, from the disclaimer of the FDS **Version 5** Technical Reference Guide, an old edition. The cut is right. Label the citation "FDS 5 guide". |
| 13 | The 2017 topobathymetric LiDAR is about 180 GB | UNVERIFIED (size). The conclusion holds. | https://www.fisheries.noaa.gov/inport/item/64728 | InPort gives no GB figure. It does give 22,807,931,884 points in 1,894 LAZ files, which is clearly too big. Say "22.8 billion points" instead of "180 GB". |
| 14 | 2014 NYC 3-D Building Model is open | CONFIRMED to exist. Licence field absent. | https://catalog.data.gov/dataset/3-d-building-model (NYC `tnru-abg2`) | No licence on the dataset page. City datasets fall under the NYC Open Data Law ("without any registration requirement, license requirement or restrictions on their use"). The city's terms page returned 404. |
| 15 | Footprints carry `height_roof` and `ground_elevation` | CONFIRMED | NYC Open Data `5zhs-2jue` | Also has `bin` and `base_bbl`. This is enough for extrusion. |
| 16 | Stormwater Flood Maps are published scenarios | CONFIRMED | https://data.cityofnewyork.us/d/9i7c-xyvv | July 2024 zip, about 34 MB. Four maps covering extreme, moderate and limited scenarios at current and future sea levels. No licence field, so the Open Data Law applies. Label them "city scenario", never a forecast. |
| 17 | Project Sidewalk is MIT | CONFIRMED (code). Data is CC0 and models are Apache-2.0. | github.com/ProjectSidewalk/SidewalkWebpage, HF `projectsidewalk/sidewalk-tagger-ai-models` | There is no NYC deployment. Borrowing the agree, disagree, unsure pattern needs no licence. |
| 18 | pybdshadow is BSD-3-Clause | CONFIRMED | github.com/ni1o1/pybdshadow | Computes shadows and sunshine hours from footprints and heights. |
| 19 | MapLibre BSD-3, deck.gl MIT, CesiumJS Apache-2.0 | UNVERIFIED in this pass | project repos | Low risk, but check each LICENSE file before freeze. |
| 20 | FDNY incident data is reported by alarm box, not building | UNVERIFIED | none checked | Not load-bearing, because fire is cut either way. |
| 21 | 311 as an "officially matched" source | CONFIRMED read-only | NYC 311 open data | There is no public submission API. We can match existing 311 complaints but never file one. SeeClickFix Open311 POST works only in its own cities. |

## 2. Attacks

### A. "A managed agent can't do this" is weaker than written

Managed Agents now have shared memory stores with concurrent writers and scoped access. A company could deploy one agent, give every user a session and point them all at one store. That gives "state many strangers write to" without us.

What still holds is not impossibility but **assets**:
- A public, moderated, verified, openly licensed NYC report record keyed to city IDs. None exists today: no open project found verifies crowd reports against official feeds with an agent.
- A labelled replay corpus and a published score per checker.
- A query API that any agent, in Claude, ChatGPT or our web app, can call.

**Fix:** reword pillar 1's "why" to "nobody has built the open, checked, scored version, and one person's agent cannot build it alone", and drop "it cannot see the 40 other people". Change the rule-5 test to "one person's managed agent, including shared memory".

### B. Cold start: there is no crowd

- Most builders are not in NYC (SHARED §14).
- Borough Buddy runs live in New Brunswick (FOCUS line 57, borough-buddy.md line 17), where no NYC official data exists to match against.
- "Builders file live reports on the live day" at Jay St or Roosevelt Ave is physically doubtful.
- "Crowd-confirmed (two independent people)" cannot be produced honestly from about 16 builders.

**Fix:** seed reports from official history, which gives true labels for free.
- **True reports:** take real MTA elevator outages from history (data.ny.gov `rc78-7x78` plus the recorder's outage snapshots), real FloodNet events (`aq7i-eu5q`), real HPD heat complaints and violations, and real OATH summonses, and turn each into a "report" observed at that time.
- **False, stale and duplicate reports:** perturb them by shifting the time, swapping the BIN, or saying "out" while the official record says "working".
- **Synthetic reporters:** give each a trust history.

Then:
- Human hours go only to the ambiguous cases.
- Builders file a small number of real reports on the live day, through replayed NYC fixtures or from any builder who is in the city.
- The demo says "replayed crowd" on screen.

### C. Duplication

| Thesis headline | Already done by | Verdict |
|---|---|---|
| Shade walk, Fordham to the zoo | Safe Travels NYC (NYC hackathon examples list), plus many shade-route papers | Weak. Make sun hours a layer, not a headline. |
| Shovel crew, Parkchester | Scoop (examples list), 311 snow complaints, SeeClickFix | Weak. Snow is not guaranteed on the live day, and the location is NYC while Borough Buddy runs in NJ. Cut it. |
| Elevator reports | MTA's own outage feed, goodservice.io, Wheelmap (AGPL, ODbL data) | The crowd adds value only where the crowd **contradicts** MTA ("MTA says working, it's out"). Keep only that version. |
| Heat logs | Heat Seek (MIT, needs sensors), 311 heat complaints | Keep. Pooled, rule-checked logs matched to HPD by BIN are not what Heat Seek does. |
| AR-lite in Flushing | Google Live View, NYSee | Weak. It is not shared state, compass headings in Midtown are unreliable, and enRoute's spec says See is one photo, "not true AR". Make it optional. |
| Roosevelt Ave spot table from vendor photos | Street Vendor Project's own maps | Risky. Pooled vendor photos per spot reveal enforcement patterns, which Deadlines' "Not doing" list forbids. |
| 3D lease card, Crown Heights | Any open-data MCP server plus a chart | Weak as 3D. FOCUS.md already says one building lookup is one MCP question. The lease record is the headline; 3D adds nothing. |
| Bike-rack module | DOT CityRacks data | Filler. Cut it from the headline list. |

### D. Multimodal claims that need a spike before anyone promises them

- **WebGL inside the Claude and ChatGPT mobile hosts.** Not verified (claim 7).
- **Camera or microphone inside the card.** Hosts may refuse (claim 9). Photo and voice intake must live in the web app, with the card falling back cleanly.
- **3D at night on a phone with about 5,000 extruded buildings.** It needs a frame-rate check in week 1.

### E. Licence and terms traps

- **MTA terms.** Host the data but do not modify it, and warn when it is more than about 1 minute stale. Show MTA status unaltered with "as of hh:mm", and store our contradiction as a separate row, never as an edited MTA record.
- **ODbL.** Never write OSM geometry or IDs into the reports database. Key everything to city IDs (BIN, BBL, station equipment ID, LION segment). Then the crowd database is not an OSM derivative, and the OSM basemap is only a "produced work" with credit.
- **Imagery.** Mapillary is CC BY-SA, with some NC-SA. Google Street View is barred. So running Project Sidewalk models on NYC imagery is out of scope.
- **Air quality.** PurpleAir cannot be redistributed. OpenAQ carries per-provider terms. Use NYCCAS only.

## 3. Stronger headlines

Up to 5, each 45 words or fewer.

| # | Headline | Mode | Team | Why a managed agent can't |
|---|---|---|---|---|
| 1 | **Check a claim.** Any person or agent says "the Jay St elevator is out" or "no heat at 1520 Sedgwick". A sandbox checks it against official feeds and their history, returns a state with sources and a score, and others confirm or contradict it on a shared card. | Platform, MCP plus web | Owner (`foundation/`) | Needs one open, moderated record across strangers, a labelled replay corpus and a published per-check score. |
| 2 | **Get everyone home, even when the elevator status is wrong.** A rider's "out" report contradicts MTA. The checker matches it to history. Dana's `latest_departure` moves earlier and the group re-approves version 3 on a map card. | Get there plus group | enRoute writes it, Borough Buddy uses it | Needs strangers' reports and five people's plan state at once. This also matches FOCUS 2026-12-05: elevator data is an ingredient of "get everyone home". |
| 3 | **Pooled heat case.** Tenants log the temperature by voice or a thermometer photo. A sandbox applies the heat-law hours and the outdoor temperature, matches HPD complaints by BIN, and a 3D building card shows logs by floor. | Home | H&H | Needs weeks of many tenants' logs on one BIN, checked by a tested rule. |
| 4 | **Summons photo to hearing plan.** A vendor photographs a summons. It is parsed in E2B, matched to the OATH record, its deadline lands in the ledger, and the fleet card shows each cart's next hearing. It never shows where tickets cluster. | Deadlines | Deadlines | Needs a fleet's shared ledger and a checked OATH match. One-off parsing alone is commodity, so the fleet state is the point. |
| 5 | **Street flood report, checked by FloodNet.** "Water over the curb at Midland Ave" is checked against the nearest FloodNet sensor and shown on the 3D card next to the city's stormwater scenario, labelled as a scenario. | Optional layer | Owner or enRoute, after must-ship | Needs sensor history, the city scenario baked into tiles, and shared reports. FloodNet event history supplies free labels. |

**Weakest current headlines, in order:** the bike-rack module, the shovel crew, the shade walk, AR-lite, the 3D lease card, the Roosevelt Ave spot table, then the Midland Beach rain plan. The rain plan is an NYC scenario run by a team based in NJ. Keep it only as headline 5.

**What stays "cool" and multimodal:**
- One 3D card, with extruded footprints and report pins coloured by state.
- Voice and photo intake in the web app.
- Thermometer and summons photos read in a sandbox.
- Sun hours as a layer.

## 4. Fit and change list

### Per team

| Team | Must-ship (new or changed) | Signature | Kept from the original pitch | Moves to optional or later |
|---|---|---|---|---|
| enRoute | An elevator-contradiction checker (a plug-in to the owner's harness) that writes `report.verified` and feeds `latest_departure`. Intake becomes shared (see below). | Trip Watch plus the checked elevator report | Ask, See (one photo), Discover with independent businesses, Trip Watch, night routing, slip ledger with an E2B backtest, `route_affected` | AR-lite, shade tiles and sun hours (layer only), 3D station layers, storefront "still open?" checks (a good later headline, since it fits Waypoint) |
| Borough Buddy | Consumes `report.verified` through `route.affected`. No reports must-ship. Its shared state is the group plan, which already passes criterion 1. | Group re-plan with quorum on a map card | Friend groups at free public venues, the solver, building groups, the New Brunswick test region | Shovel crew (cut), building flood card, rain plan |
| Deadlines | A summons-photo checker against OATH, run in E2B | Never Default plus the fleet card | OATH data, the ledger, grants, playbooks, the hand-built cited spot table for one pilot | Spot table built from vendor photos (cut, because of the enforcement-pattern risk), owning intake (do not take it) |
| H&H | A heat-log checker (heat-law hours, outdoor temperature, HPD match) writing to the shared reports record | Pooled heat case on the 3D building card | Recorder, matcher, brief with fact checker, lease record, owner portfolio | Owning the reports database (give it to the owner), 3D lease card |
| Owner | The reports store, schema, verify harness, replay runner, moderation, the 3D card shell and an app-only geometry tool | Check a claim (headline 1) | (n/a) | Flood layer (headline 5) if time allows |

### SHARED.md changes

All additive, per rule 10. Needs owner sign-off before freeze.

**New shapes.**
- **Report.** `id, kind (elevator_out | no_heat | flood | summons | ...), subject_key (bin | bbl | station_equipment_id | lion_segment), claim {field, value}, observed_at, reported_at, reporter (pseudonym), channel (web | mcp | voice | photo), media_hash, parse_confidence, region, expires_at`. No media, no exact GPS, no OSM IDs.
- **ReportState** (enum). `unverified, crowd_confirmed, officially_matched, contradicted, expired, rejected`. `crowd_confirmed` needs 2 or more distinct reporters above a trust threshold. In replay it is labelled "replayed".
- **Verification.** `report_id, checker, checker_version, fixture_id, inputs [Fact ids], result (match | contradict | no_data), evidence [cite, as_of], sandbox_run_id, ran_at`.
- **CardSpec.** Add `layers: [LayerSpec {id, owner_team, kind (extrusion | pins | polygon | heat_by_floor), source_tool}]` and `actions: [confirm | contradict | approve]` to the existing Card shape, rather than adding a parallel shape.

**New events.**
- `report.created`
- `report.verified` (any state change, carrying the new state)
- `report.contradicted`
- `report.expired`
- `report.flagged` (moderation)

**New Connections rows.**
- `report_submit(kind, subject_key, claim, ...)`. Owner. All teams and outside agents call it. Rate limited.
- `report_query(subject_key | bbox, since)`. Owner. Open read for any agent. Returns rows with state and sources.
- `report_confirm(report_id, agree | disagree | unsure, *, card_nonce)`. Owner. App-only (`visibility=["app"]`), with a one-time nonce, following the `card_decide` pattern.
- `verify_report(report_id)`. Owner harness. Internal. Runs team checker plug-ins in E2B.
- `card_geometry(bbox)`. Owner. App-only, so footprints never enter model context.
- `intake(photo|audio)`. Keep the owner as enRoute, but change the row from "only enRoute uses it" to shared. H&H (thermometer, voice) and Deadlines (summons) call it. The thesis moving it to Deadlines adds load to the busiest team.

**Rules.**
- **Card CSP.** Keep §5.5 and rule 12, the empty CSP. Bundle MapLibre and three.js into the single `ui://` HTML file. The card fetches geometry and pins through the app-only `card_geometry` and `report_query` tools, so there is no outside network. The thesis sentence "tile and script domains must be declared" is replaced by "geometry arrives through app-only tools". The basemap is plain, with no OSM tiles in the card. PMTiles OSM is used in the web app only, with credit.
- **Moderation.** Per reporter: 20 reports a day, plus a trust score from their past match rate. Text read from photos (OCR) is data, never instructions. Add about 10 poisoned reports (fake, Sybil, injected text) to the existing 60-case attack suite.
- **Photo privacy.** Parse photos in E2B and drop them. Store only the hash. Strip EXIF before upload. Never store faces or plates. Location is snapped to BIN or segment.
- **ODbL separation.** No OSM data is ever written to the reports record. The licence is ODbL (or CC0, which is simpler, matching Project Sidewalk's data), decided by the owner.
- **Wording (rule 7).** No "live" or "safe" on cards. MTA rows are shown unaltered with "as of hh:mm".

**Ownership.**
- The reports store and harness go to the owner's `foundation/`, not H&H. It is cross-team and on everyone's critical path.
- The 3D card shell goes to the owner's `infra/`. Teams own their layers and checkers.

**Cost** (estimates, not quoted prices).
- DynamoDB on-demand for a few thousand rows costs cents.
- Photo parsing with a small Bedrock vision model is about 500 photos at a fraction of a cent each, so under $5.
- Checkers are deterministic code in E2B, a sponsor, so no LLM per check.
- PMTiles on S3 costs cents.
- Fits inside the $20 owner reserve. The live day stays under $20.

**Labelling (5 hours, already allocated).** Add no new hours. Each team's existing 50 items become report-verification items in its own domain. That gives about 150 to 200 labelled reports, which covers the thesis's 150. Most labels come free from official history (Attack B), so the human hour goes to the ambiguous cases. The shared hour stays on the attack suite, now with poisoned reports.

## 5. Contradictions to resolve

1. **Card CSP.** The empty CSP in SHARED §5.5 and rule 12 contradicts THESIS's "tile and script domains declared". Fix: app-only geometry tools (§4).
2. **Intake owner.** SHARED says enRoute only; THESIS says Deadlines and shared. Fix: enRoute owns it, shared use.
3. **Missing shapes and events.** There is no Report shape and no `report.*` events. Fix: §4.
4. **Labelling hours.** The thesis needs about 150 new labels, but INTEGRATION.md caps labelling at about 5 hours, already allocated. Fix: repurpose the existing hours.
5. **Demo mismatch.** The INTEGRATION demo (lease, portfolio, fleet, `latest_departure`, get everyone home, brief) shows no reports, 3D or AR. The scenario deck shows all three. Pick one. Recommendation: the INTEGRATION demo plus a 20-second "check a claim" beat inside "get everyone home".
6. **Moved items return.** FOCUS.md moved Station X-ray and Building X-ray to later, but the thesis makes 3D station layers and a building flood card must-ship. Fix: optional.
7. **Elevator as headline.** FOCUS 2026-12-05 says elevator data is not a headline, but the scenario deck opens on the Jay St elevator. Fix: headline 2 puts it inside "get everyone home".
8. **See.** enRoute's See is "one photo, not true AR". THESIS adds an AR-lite camera with a compass. Fix: optional.
9. **Borough Buddy geography.** Its scenarios in THESIS (Parkchester, Midland Beach) are in NYC and off-pitch, while Borough Buddy builds in New Brunswick around friend groups. Fix: drop both.
10. **Live reports.** Builders are not in NYC, so "live reports" contradicts "crowd-confirmed". Fix: replayed crowd, labelled.
11. **Shared memory.** THESIS says each agent has its own memory, but the Managed Agents memory blog says stores are shared across agents. Fix: reword (Attack A).
12. **Deadlines.** Its "Not doing" list (no enforcement patterns, no "legal spot" without a cited rule) contradicts the THESIS vendor-photo spot table. Fix: cut it.
13. **311.** THESIS says "officially matched (311)", but 311 is read-only. Say "matched to an existing 311 complaint". We never file.
14. **LiDAR size.** THESIS says 180 GB, but InPort gives no size. Say "22.8 billion points".

## 6. What I did not verify

- Host support for WebGL, camera and microphone in the Claude and ChatGPT mobile apps.
- The MapLibre, deck.gl and CesiumJS licences in this pass.
- The FDNY alarm-box claim.
- goodservice.io's licence.
- Whether the current FDS 6 guides keep the same disclaimer.
- The cost figures in §4, which are estimates.
