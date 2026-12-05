# Platform: the open "check a claim" layer for NYC

Rewritten 2026-12-05 to the fixed thesis in THESIS.md. Contracts (names, shapes, owners) are in SHARED.md.

## What it is, with one example

A tenant in Washington Heights sends a thermometer photo: "61°F in my living room at 11 pm." The platform turns it into a Report keyed to her building's BIN (the city's building ID), checks it in a sandbox against the heat law (62°F minimum from 10 pm to 6 am, October 1 to May 31), the outdoor temperature that night, and HPD (the city's housing agency) complaints for the same building. It returns `verified`, with sources and "as of" times, and a published replay score for the heat check. Her neighbours see the same building card, and each report they add makes the pooled heat case stronger.

**Definition.** An open NYC "check a claim" layer. Any person or agent submits a report by photo, voice or text about a building, station or street. A sandbox checks it against official city data and its history. The result is shared with its sources, a state and a published replay score, on a 3D or map card that others can confirm or contradict.

## The standard

Every headline and every contributed module must pass all four:

1. **Checked against the city.** A sandboxed check against official data or a tested rule, with a replay score.
2. **Shared and correctable.** The result lives in the open record and others can confirm or contradict it.
3. **Sourced and timed.** Every fact shows its source, "as of" time and state.
4. **Leads to an action.** It changes a route, a plan, a case file or a ledger entry, and a person approves.

**Rule.** All four, or it is not a headline. Overnight runs, 3D and voice are features, never reasons on their own.

## The honest moat

Claude Managed Agents already have cloud sandboxes, schedules, MCP servers and shared memory stores with several writers, and they run on Amazon Bedrock. We do not claim they "can't" do this. What we have that they do not ship with:

- **The open, moderated, verified record** of NYC reports, keyed to city IDs.
- **The labelled replay set**: about 150 to 200 reports with known answers, built mostly from official history.
- **Published per-check scores**: precision and recall per state, per check.
- **Tested joins** from a report to a building, lot, station elevator or street segment.

A managed agent is a likely caller of our tools, not a rival.

## What it is built on (hosts)

| Group | What | How we use it | Licence (re-check on day 1) |
|---|---|---|---|
| Upstream MCP servers | BetaNYC nyc-311-mcp, mta-mcp, nyc-council-mcp, ny-data-registry-mcp; socrata-mcp-server; nyc-property-intel | Called as tools at pinned versions | MIT |
| Copyleft tools | nycdb, JustFix who-owns-what | Separate services, never copied in | AGPL code and CC BY-NC-SA data; GPL |
| Permissive civic code | Heat Seek; NYC Public Swimming Pools; OldNYC; NYPL Building Inspector | Adapted with credit | MIT; MIT; Apache-2.0; Apache-2.0 |
| Crowd model | Project Sidewalk | Model for agree, disagree, unsure confirmations and labelled validation | MIT code, CC0 data, Apache-2.0 models |
| Map and 3D | MapLibre GL JS, deck.gl, three.js | Bundled into the card (no outside loads) | BSD-3, MIT, MIT |
| City geometry | Building footprints `5zhs-2jue` (with `height_roof`, `ground_elevation`, `bin`, `base_bbl`); 2014 3-D Building Model `tnru-abg2` | Extruded buildings on the card via `card_geometry` | NYC open data; 3-D model terms to re-check |
| Floods | FloodNet sensors `aq7i-eu5q`; Stormwater Flood Maps `9i7c-xyvv` | Optional flood check; the map is a city scenario, never a forecast | NYC open data; re-check |
| Official records | MTA elevator history `rc78-7x78` plus recorder snapshots; HPD complaints `ygpa-z7cr` and violations `wvxf-dwi5`; OATH hearings `jz4z-kudi` | What checks compare reports against | MTA terms (show unaltered, warn when stale); NYC open data |
| Recorder sources | 254 open-data sources from nyc-module-kit | Snapshots, terms checked per manifest | Per source |
| Ideas only | Hackathon projects with no licence (Lapse, ROOT, Reachable NYC, AirAware) | Ideas, never code | None |

Not used: Google 3D Tiles and Street View, OSM data in the reports database (OSM is ODbL, the Open Database License; PMTiles OSM basemaps are allowed in the web app only, with credit), PurpleAir (no redistribution; use NYCCAS).

## What we add

- **Reports database**: many writers, city IDs, states (submitted, checking, verified, contradicted, unverifiable, expired, flagged), a "replayed" label, moderation, rate limits, expiry.
- **Verification harness**: `verify_report` runs each team's check in an E2B sandbox, with saved inputs so every check replays.
- **Replay set and published scores**: per-state precision and recall for every check.
- **Shared intake**: photo, voice or text to a structured report; the photo is dropped after parsing.
- **City memory**: the recorder keeps what feeds drop, so checks can use history.
- **One 3D and map card shell** with team layers and confirm, contradict and approve actions.
- **One ledger** (Deadlines): standing permissions, receipts, Undo.

## How to contribute a module

Add `modules/<name>/` with a README, `service.py`, keyless tests and a `manifest.json`. On top of the existing fields (sources and terms, place keys, fact fields, exposed functions, calls with a reduced mode), the manifest declares:

- `report_types`: each with its `kind`, its city key (`bin`, `bbl`, `station_equipment_id` or `lion_segment`), `expires_after`, and the official source it is checked against.
- `verify_handlers`: one per report type, a pure function that takes the Report plus saved inputs and returns a Verification. No network, no keys, no LLM call needed.
- `card_layers`: each a LayerSpec (`id`, `kind`, `source_tool`).
- `replay_fixtures`: at least 10 labelled reports per type.

`scripts/check_modules.py` checks the manifest and runs the fixtures. Once merged, the module's reports land in the shared record, its check runs in the harness, its score is published, and its layer appears on the card.

## Risks

| Risk | What we do |
|---|---|
| No real crowd in a capstone | Seed from official history, label "replayed"; a few builder reports; one live day |
| False or hostile reports | Moderation, trust from each reporter's past match rate, rate limits, ~10 poisoned reports in the attack suite |
| Text in photos telling the agent what to do | Text read from photos is data, never instructions |
| Privacy | Photos dropped after parsing, EXIF stripped, faces blurred on device, location snapped to a building or segment |
| Licence slips | OSM never in the database; MTA rows unaltered; libraries bundled and re-checked; copyleft tools kept separate |
| Hosts block WebGL, camera or microphone | Day-1 test in the Claude and ChatGPT mobile apps; the web app is the fallback; every card has a 2D or text fallback |
| A check looks right but is not | Published scores; "unverifiable" is a real state, not a failure |
| Overclaiming | "Candidate route", "matched to an existing 311 complaint", "scenario, not forecast" |
