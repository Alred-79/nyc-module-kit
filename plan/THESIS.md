# Thesis: check a claim, NYC

Fixed 2026-12-05. This replaces the earlier "ground-truth layer" draft. Contracts are in SHARED.md, the platform view is in PLATFORM.md, and the demo is in INTEGRATION.md.

## The idea in one sentence

An open NYC "check a claim" layer: any person or agent reports what they see at a building, station or street by photo, voice or text; a sandbox checks the report against official city data and its history; and the result is shared with its sources, a state and a published replay score, on a 3D or map card that others can confirm or contradict.

## A concrete example first

At 7:10 am a rider at Jay St-MetroTech photographs an "out of service" sign on the elevator to the Manhattan-bound platform. The MTA (the city's subway and bus agency) feed still says the elevator works.

1. **Report.** The photo goes through the shared `intake` tool. It becomes a Report: kind `elevator_out`, the station equipment ID, the time seen. The photo is dropped and only its hash is kept.
2. **Check.** `verify_report` runs enRoute's elevator check in an E2B sandbox (a throwaway computer with no internet and no keys). It compares the report with the MTA outage feed, the recorder's past snapshots of that feed, and other reports for the same elevator.
3. **State.** The MTA feed as of 07:08 still says "working", but the check finds two other rider reports and this elevator's history in the recorder (the MTA posted its last four outages here late). The result is `verified`, with `official_status: disagrees`, so the card reads "Rider reports contradict the MTA feed (as of 07:08)" and lists both sources. It also shows the check's published replay score, for example "right on 54 of 60 replayed cases".
4. **Shared.** Anyone looking at that station sees the same card. A second rider taps "confirm". A friend group whose plan used that elevator gets `route.affected`, one friend's latest departure moves 12 minutes earlier, and the group re-approves the plan.

That is the whole product in miniature: report, check, state, share, and act.

## Be honest about the crowd

We will not have thousands of users in a capstone. So the crowd is shown honestly:

- Most reports are **seeded from official history** (past MTA elevator outages, past HPD heat complaints, past OATH summonses, past FloodNet readings), turned into reports, and labelled **"replayed"** on every card.
- A few **builder reports** (from us, on real visits) are added and labelled as such.
- On the one live day, live reports are shown next to replayed ones, never mixed in silently.

## Be honest about the moat

Claude Managed Agents already have cloud sandboxes, schedules, MCP servers and shared memory stores that several agents can write to, and they run on Amazon Bedrock. So "a managed agent can't do this" is not our moat. Our moat is **assets**:

1. **The open, moderated, verified record.** Many writers, city IDs, states, moderation, expiry. Each report gets more useful as others confirm or contradict it.
2. **The labelled replay set.** About 150 to 200 reports with known right answers, mostly built from official history plus false, stale and duplicate variants.
3. **Published per-check scores.** Every check (elevator, heat, summons, flood) shows its precision and recall on the replay set. Nobody else publishes this for NYC claims.
4. **Tested joins.** Report to building (BIN), tax lot (BBL), station equipment, street segment (LION), each with a test.

Anyone, including a managed agent, can call our tools. That is the point: we are the layer they call.

## The standard (every headline must pass)

1. **Checked against the city.** The claim is checked in a sandbox against official data or a tested rule, and the check has a replay score.
2. **Shared and correctable.** The result lives in the open record, and other people can confirm or contradict it on the card.
3. **Sourced and timed.** Every fact shows its source, its "as of" time and its state.
4. **Leads to an action.** The result changes something a person does: a route, a plan, a case file, a ledger entry. The person approves; nothing is filed or paid without a tap.

**Rule.** A headline must meet all four. "It runs overnight" or "it is in 3D" is a feature, never a reason on its own.

## Headlines

| Who | Headline | Check against |
|---|---|---|
| Owner | The "check a claim" API: `report_submit`, `verify_report`, `report_query`, `report_confirm` | Each team's check |
| enRoute + Borough Buddy | An elevator report contradicts the MTA, one friend's latest departure moves, and the group re-approves | MTA elevator outage history and feed |
| Home & Housing | A pooled heat case on a 3D building card, heat reports verified against HPD (the city's housing agency) | Heat-law hours, outdoor temperature, HPD complaints by BIN |
| Deadlines | A summons photo checked against the OATH (the city's hearings office) record, then the ledger | OATH hearings data |
| Optional (owner) | A street flood report checked against FloodNet, beside the city's stormwater map | FloodNet sensors; the stormwater map is a scenario, never a forecast |

## Cut or moved to later

- **Cut as headlines:** bike racks, the shovel crew, the shade walk, the rain plan, the vendor spot table parts that look like enforcement tracking.
- **Later ideas only:** AR-lite camera view, the 3D lease card, shade layers, the building flood card.
- **Cut entirely:** fire simulation, Google 3D Tiles and Street View, a "safe route" promise (we only say "candidate route").

## Who owns what

- **Owner:** the reports database and the verification harness (`foundation/`), the 3D card shell (`infra/`, next to the web app and the MCP App), moderation, replay seeds, published scores.
- **Teams:** their report types, their checks (`verify_report` handlers for their types), and their card layers.
- **enRoute** keeps `intake` (photo, voice, text) and it becomes shared: every team calls it.

## What stays from earlier decisions

The approval ledger with standing permissions and Undo (Deadlines). The recorder, matcher and brief (Home & Housing, the owner starts the recorder). The route planner and `latest_departure` (enRoute). The solver, `solve_group` and building groups (Borough Buddy, with New Brunswick as its test region). The MCP App with app-only tools, on-device face blur, E2B per-job sandboxes. About $100 of AWS and about 5 hours of labelling. One live day.

## Licences and data rules (short)

- OSM (OpenStreetMap) data is under the ODbL (Open Database License). It is never written into the reports database. Reports use city IDs only.
- MTA rows are shown unaltered, with "as of hh:mm".
- 311 is read-only: "matched to an existing 311 complaint", never "filed".
- NOAA LiDAR is described as "22.8 billion points".
- Map and 3D libraries (MapLibre, deck.gl, three.js) are bundled into the card, with licences re-checked on day 1.
