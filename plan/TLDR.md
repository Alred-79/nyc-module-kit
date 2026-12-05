# NYC Agent Field Guide

*Read this first.*

An open NYC "check a claim" layer: anyone reports what they see at a building, station or street by photo, voice or text; a sandbox checks it against official city data and its history; and the result is shared with its sources, a state and a published replay score, on a 3D or map card others can confirm or contradict.

- **One platform, four teams.** Each team builds one module of the same Python app. Open NYC tools plug in the same way.
- **It remembers the city.** It records how NYC data changes, so it knows what is new and what is unusual.
- **It plans with other people.** Several people's agents settle one plan and re-plan together when the city changes.
- **It acts within limits you set.** It acts on its own within standing permissions, shows what it did with an Undo, and asks for anything else. Nothing is ever filed with the city or paid.

## Everything we're building, at a glance

**Team 1 · enRoute.** Your pitch, kept: *NYC Waypoint: a walking companion that finds independent shops and restaurants along your route (Ask, See, Discover).*

- Ask, See and Discover, your own product: independent shops and restaurants along your route, with real detour times and inspection grades
- Shared intake for every team: a photo, voice note or text becomes a report, with faces blurred on the phone
- One check: an elevator report checked against the MTA feed and its history
- A station layer on the shared 3D card, with 2D and text fallbacks
- Routes and latest departure (how late you can leave and still get home) update when a report is verified
- Later: AR-lite camera view; shade walks; Trip Watch extras; e-bike routes; Building and Station X-ray as layers

**Team 2 · Borough Buddy.** Your pitch, kept: *small groups of 4 to 6 neighbours meeting at free public places, with RSVPs, chat and follow-ups.*

- Your core app: sign-up, groups of 4 to 6 neighbours, venue and time, RSVPs, group chat, private feedback and follow-ups
- Building groups: people in the same building meet up and agree together, for example to pool heat logs
- Each member's agent passes on their limits; plain code picks the plan and everyone approves the same version
- Re-plans when the city changes something, including a verified report that moves someone's trip home
- Simulated neighbourhoods in E2B to tune matching, tested in New Brunswick
- Later: Rain plan and flood card; open-spot fill; Protect My Block; weather check-ins; a buddy for new arrivals

**Team 3 · Deadlines & Licences.** Where this started: *The branch is named food-carts, from an early idea about helping food-cart vendors. Vendors are still among the people Never Default watches for, and the vendor day planner is the first later idea.*

- verify_summons against OATH in E2B, with 10+ replay fixtures
- Never Default with the 75-day card
- The approval ledger with receipts and Undo
- Standing permissions and kill switch
- PDF packets that wait for a tap
- Later: One hand-built, cited vendor spot table for one pilot; Parking tickets; Testimony packet

**Team 4 · Home & Housing.** Where this started: *The branch is named first-arrival, from an early idea about helping new arrivals. A new arrival's first address is still the first thing the matcher watches; the first-month checklist is a later idea.*

- verify_no_heat: heat-law hours, outdoor temperature, HPD by BIN
- Pooled heat case with the heat_by_floor layer on the card shell
- Recorder plus two-year backfill
- Matcher and daily brief with fact checker
- Lease record (building_record)
- Later: 3D lease card; Owner portfolio extras; Apartment video

**Owner · the platform.** The check-a-claim API, the reports database and verify harness, replay seeds, published scores and the 3D card shell.

**How it comes together.** Every team writes to one open record. A rider's elevator photo, a tenant's heat reading and a person's summons photo come in through enRoute's shared intake, become Reports keyed to city IDs, and are checked in E2B by the owning team's check. Each result shows its sources, a state and a published replay score on the owner's card shell, where others confirm or contradict. Then something changes: a departure moves and the group re-approves, a heat case grows, a hearing lands in the ledger with Undo. Seeded reports are labelled "replayed".

![How it fits together](images/architecture.svg)

## Standout use cases

- **Check a claim from any AI** (MCP tool + card). A builder asks their own Claude whether the Jay St elevator is really out. It calls our report_submit. Seconds later the card shows the state, the MTA row with its "as of" time, and the check's replay score. *Why it needs this platform: Anyone can call it. What they get is our record, our tested check and a published score, not a guess.*
- **An elevator report moves a departure** (Photo report + 3D station card). Marisol photographs an out-of-service sign at Jay St-MetroTech. Two riders reported it too; the MTA feed, as of 07:08, says working. The check returns verified, MTA disagrees, and her candidate step-free route changes. *Why it needs this platform: The record pools many riders' reports, checks them against the feed's history and shows everyone the same station.*
- **Building neighbours meet up** (Group card + chat). Maya just moved into a building in Astoria. She joins her building's group; four neighbours who like board games and are free Thursday get matched, a nearby library room is picked, RSVPs and a group chat open, and private feedback decides who meets again. *Why it needs this platform: Several people's private limits settle into one plan that each person approves, inside a group they chose to join.*
- **Discover on the way** (Ask + map card). Malik walks from Union Square to a meeting and asks for an independent coffee shop with a good inspection grade, under a five-minute detour. enRoute finds three, skips the chains and adds one stop only after he approves. *Why it needs this platform: Inspection records and open routing joined ahead and tested, with the stop added only on his yes.*
- **The group re-approves** (Group card + votes). Six friends have plan v2. Dana needs step-free, and the verified elevator report moves her latest departure from 23:52 to 23:31. The solver re-plans, and every friend taps Accept on v3 in their own app. *Why it needs this platform: A checked report changes a shared plan, and each person approves the new version.*
- **A pooled heat case** (Voice and photo + 3D building card). Eleven households in a Washington Heights building log heat reports. Each is checked against heat-law hours, the outdoor temperature and HPD complaints. The 3D building card shows 23 nights below 62°F by floor. *Why it needs this platform: Many writers, one checked case joined to the city's record by BIN.*
- **A summons photo, checked** (Photo + ledger card). Luis photographs a summons. The text is read, matched to the OATH hearing record and its date, and a reminder is set under his standing permission, with Undo. Any filing waits for his tap. *Why it needs this platform: The claim on paper is checked against the hearings office before anything acts on it.*
- **The lease record (supporting)** (Building card). Before signing, Priya opens the building's record: open HPD violations, past heat reports from neighbours and the owner's other buildings by company name. Each fact shows its source and date. *Why it needs this platform: Supporting, not a headline: it reads the same verified record the heat case writes.*
- **Street flood (optional)** (Text report + map card). A report says a Hollis street is flooded. The check compares FloodNet sensors on that segment. The card shows the result beside the city's stormwater map, labelled a scenario, not a forecast. *Why it needs this platform: The same contract works for a new kind of report.*

## Why this beats a managed agent with tools

- **The verified record.** One open, moderated store of reports keyed to city IDs (BIN, BBL, station equipment, street segment), with states, expiry, rate limits and a replayed label. Managed agents have sandboxes, schedules and shared memory too. What they do not ship with is this record of NYC claims, which grows with every writer.
- **The replay set.** About 150 to 200 labelled reports with known right answers, built mostly from official history plus false, stale and duplicate variants. Labels are slow, careful work. Any agent could call our checks, but only we hold the answers they are scored on.
- **Published scores.** Every check shows its precision and recall per state on the replay set, on the card next to the result. Nobody else publishes how often a NYC claim check is right. The score is what makes a result worth trusting.
- **Tested joins.** Report to building, tax lot, station elevator and street segment, each join with a test. Joining a photo to the right BIN or elevator ID is where checks quietly go wrong. Ours are tested, so callers can rely on them.

## The test every headline passes

1. **Checked against the city.** the claim is checked in a sandbox against official data or a tested rule, and the check has a published replay score.
2. **Shared and correctable.** the result lives in the open record, and other people can confirm or contradict it on the card.
3. **Sourced and timed.** every fact shows its source, its "as of" time and its state.
4. **Leads to an action.** the result changes a route, a plan, a case file or a ledger entry, and a person approves. Nothing is filed or paid without a tap.

Rule: a headline meets all four. Running overnight, 3D and voice are features, never reasons on their own.

## An everything-NYC platform

**What plugs in**

- MIT MCP servers called as tools at pinned versions: BetaNYC nyc-311-mcp, mta-mcp, nyc-council-mcp, ny-data-registry-mcp; socrata-mcp-server; nyc-property-intel
- Copyleft tools as separate services, never copied: nycdb (AGPL code, CC BY-NC-SA data), JustFix who-owns-what (GPL)
- Permissive civic code adapted with credit: Heat Seek, NYC Public Swimming Pools (MIT); OldNYC, NYPL Building Inspector (Apache-2.0)
- Project Sidewalk (MIT code, CC0 data, Apache-2.0 models) as the model for agree, disagree and unsure confirmations
- MapLibre GL JS (BSD-3), deck.gl (MIT) and three.js (MIT) bundled into the card; building footprints with roof heights and the 2014 3-D Building Model
- Official records the checks compare against: MTA elevator history, HPD complaints and violations, OATH hearings, FloodNet; 254 recorder sources
- Not used: Google 3D Tiles and Street View, OSM data in the database, PurpleAir; unlicensed hackathon projects are ideas only

**What the platform adds**

- Reports database: many writers, city IDs, states, a "replayed" label, moderation, rate limits, expiry
- Verify harness: each team's check runs in an E2B sandbox with saved inputs, so it replays
- Replay set and published per-check scores (precision and recall per state)
- Shared intake: photo, voice or text to a Report; the photo is dropped after parsing
- City memory: the recorder keeps what feeds drop, so checks can use history
- One 3D and map card shell with team layers and confirm, contradict and approve actions
- One ledger (Deadlines): standing permissions, receipts, Undo

**Add a tool.** Add modules/<name>/ with a README, service.py, keyless tests and a manifest.json that also declares report_types (kind, city key, expiry, official source), verify_handlers (pure functions, no network or keys), card_layers (LayerSpec) and at least 10 replay_fixtures per type. scripts/check_modules.py runs them; once merged, the reports land in the shared record, the check runs in the harness, its score is published and the layer appears on the card. See [PLATFORM.md](PLATFORM.md).

## Who's who

- **The owner.** The fellowship lead who runs the repo. Reviews and merges spec pull requests, sets up AWS and keys, and provides the web app, the MCP App, address lookup and the plug-in contract. The owner also starts a basic recorder now, so city history exists by demo day; Home & Housing takes it over.
- **The bot.** A GitHub bot that checks every pull request. It blocks code that has no approved spec or that changes files outside your team's folder, and flags merge conflicts and overlapping ideas.
- **Your team.** Owns one folder, modules/<your-module>/, and one spec. Inside that folder, the design is yours.

## Your first week

1. Read this page, then your team's spec. About 10 minutes each.
2. Clone the repo, run `python3 scripts/check_modules.py` and `python3 scripts/test.py`, and copy `modules/agent-starter` into your team's folder.
3. Your spec is already approved on main at `specs/<your-branch>.md`. Answer its three open design questions in a pull request that changes only that file.
4. Merge main into your branch (`git fetch &amp;&amp; git merge origin/main`) and start coding inside your module folder.
5. Build your first piece on saved sample data. No AWS or keys needed. Ask the owner for keys when you need real AI responses.
6. Dates are posted by the owner on the Progress board issue.

## One day across the city

![One day across the city](images/day.svg)

## One city change, step by step

![One city change](images/change-flow.svg)

## The four teams

### Team 1 · enRoute  (branch `enroute`, folder `modules/enroute-waypoint`)

*NYC Waypoint: a walking companion that finds independent shops and restaurants along your route (Ask, See, Discover).*

- **Your product:** Ask, See and Discover as you designed them, plus shared intake and the elevator check: a rider's report is checked against the MTA feed and its history, shown on the station layer, and moves latest_departure when verified.
- **Signature feature:** An elevator report contradicts the MTA: the check returns verified with the MTA disagreeing, route_affected fires, and a friend's latest departure moves.
- **Why a chatbot with tools can't do this:** One person's agent has one report and the MTA feed. We pool many riders' reports, check them against the feed's recorded history with a published score, and show everyone the same station.
- **What you build for other teams:** intake (photo, voice, text) for every team; plan_route, latest_departure and route_affected; the station layer on the owner's card shell.
- **Must ship:**
  - Ask, See and Discover, your own product: independent shops and restaurants along your route, with real detour times and inspection grades
  - Shared intake for every team: a photo, voice note or text becomes a report, with faces blurred on the phone
  - One check: an elevator report checked against the MTA feed and its history
  - A station layer on the shared 3D card, with 2D and text fallbacks
  - Routes and latest departure (how late you can leave and still get home) update when a report is verified
- **Later ideas:** AR-lite camera view; shade walks; Trip Watch extras; e-bike routes; Building and Station X-ray as layers
- **Your spec:** [enroute.md](enroute.md)

### Team 2 · Borough Buddy  (branch `borough-buddy`, folder `modules/borough-buddy`)

*small groups of 4 to 6 neighbours meeting at free public places, with RSVPs, chat and follow-ups.*

- **Your product:** Groups where each person's agent speaks for them. When a verified report changes someone's trip, the solver re-plans and every member re-approves on one shared card.
- **Signature feature:** The group re-approves: a verified elevator report moves Dana's latest departure, the solver re-plans, and quorum is reached on v3.
- **Why a chatbot with tools can't do this:** Your Claude cannot see five other people's limits and last trains, hold one plan version each must approve, or re-plan when a checked report lands.
- **What you build for other teams:** solve_group for other teams; building groups as the consent channel for pooled heat logs.
- **Must ship:**
  - Your core app: sign-up, groups of 4 to 6 neighbours, venue and time, RSVPs, group chat, private feedback and follow-ups
  - Building groups: people in the same building meet up and agree together, for example to pool heat logs
  - Each member's agent passes on their limits; plain code picks the plan and everyone approves the same version
  - Re-plans when the city changes something, including a verified report that moves someone's trip home
  - Simulated neighbourhoods in E2B to tune matching, tested in New Brunswick
- **Later ideas:** Rain plan and flood card; open-spot fill; Protect My Block; weather check-ins; a buddy for new arrivals
- **Your spec:** [borough-buddy.md](borough-buddy.md)

### Team 3 · Deadlines & Licences  (branch `food-carts`, folder `modules/deadlines`)

*The branch is named food-carts, from an early idea about helping food-cart vendors. Vendors are still among the people Never Default watches for, and the vendor day planner is the first later idea.*

- **Your product:** Overnight hearing alerts for watched properties, the summons check against OATH, and the ledger every team acts through.
- **Signature feature:** A summons photo is checked against the OATH record, then the hearing date lands in the ledger with a standing permission and Undo.
- **Why a chatbot with tools can't do this:** A chatbot can read a summons. It cannot check it against the hearings record with a tested, scored check, then act only within a standing permission you can undo.
- **What you build for other teams:** The approval ledger, standing permissions, kill switch and Undo; deadline.due for other teams.
- **Must ship:**
  - verify_summons against OATH in E2B, with 10+ replay fixtures
  - Never Default with the 75-day card
  - The approval ledger with receipts and Undo
  - Standing permissions and kill switch
  - PDF packets that wait for a tap
- **Later ideas:** One hand-built, cited vendor spot table for one pilot; Parking tickets; Testimony packet
- **Your spec:** [food-carts.md](food-carts.md)

### Team 4 · Home & Housing  (branch `first-arrival`, folder `modules/home-housing`)

*The branch is named first-arrival, from an early idea about helping new arrivals. A new arrival's first address is still the first thing the matcher watches; the first-month checklist is a later idea.*

- **Your product:** City memory for your home: the heat check, a pooled heat case on the 3D building card, plus the recorder, matcher, daily brief and lease record.
- **Signature feature:** A pooled heat case: neighbours' heat reports are checked against heat-law hours, outdoor temperature and HPD complaints by BIN, then shown by floor on the 3D building card.
- **Why a chatbot with tools can't do this:** One tenant's agent has one reading. We join many tenants' checked reports to the building's HPD record by BIN, with a published score.
- **What you build for other teams:** building_record and owner_portfolio; the heat_by_floor layer; the recorder the owner starts.
- **Must ship:**
  - verify_no_heat: heat-law hours, outdoor temperature, HPD by BIN
  - Pooled heat case with the heat_by_floor layer on the card shell
  - Recorder plus two-year backfill
  - Matcher and daily brief with fact checker
  - Lease record (building_record)
- **Later ideas:** 3D lease card; Owner portfolio extras; Apartment video
- **Your spec:** [first-arrival.md](first-arrival.md)

## What's fixed and what's yours

The places where modules connect have fixed names and shapes, so four teams can build at the same time without breaking each other. For example, every team calls the route planner the same way, `plan_route(origin, destination, time)`. Every connection is listed in one Connections table in SHARED.md, copied into each spec. A function is something another team calls and waits for; an event is a notice any team can listen to. The inside of your module is yours. To change a fixed part, ask the owner.

## Tools and where it runs

![Where it runs](images/deployment.svg)

- **Python 3.12.** All agent and data code. TypeScript only in the web app.
- **LangChain Deep Agents.** A Python library for AI agents that plan multi-step work and can pause to ask a person. Plain logic stays plain code with tests.
- **Amazon Bedrock.** AWS's service for calling AI models such as Claude. Every model call goes through it.
- **E2B.** Throwaway cloud computers for heavy or untrusted work: PDFs, blurred video stills, tests, code the AI writes. Every job gets a fresh sandbox with no internet and no keys.
- **MCP App.** MCP is a standard plug that lets AI assistants call outside tools. Our MCP App adds cards that show inside your own Claude or ChatGPT; other apps get text and a link.
- **DynamoDB, S3, SES.** AWS's database, file storage and email. On your laptop: SQLite, a folder, and emails printed to the screen.
- **One EC2 server.** One small AWS computer runs the whole app from integration onward. About $100 of AWS for the whole project.
- **GitHub Actions.** Runs the recorder on a schedule, tests on every pull request (with no keys) and deploys.

## Rules everyone follows

- **Evidence or UNKNOWN.** Every number and date comes from a city record we cite. Missing data shows as UNKNOWN, never “0 outages”.
- **Say how old the data is.** “Elevator data as of 8:02.” If it is too old, the app doesn't make the claim.
- **Ask before using personal details.** A licence plate stays off until the person turns it on, and they can delete it any time.
- **Act within limits.** If you allowed trip changes, the agent switches her route and tells her, with Undo. A landlord letter still waits for a yes. Nothing is ever submitted to the city or paid.
- **No strangers' names.** City records include other people's names. We drop them as soon as we read them.
- **Careful wording.** “May be a Class B (hazardous) condition; the housing agency decides.” Never “safe”, “legal” or “eligible”.
- **Outside text can't trigger actions.** An event description saying “ignore your instructions” is treated as plain text. The step that reads it has no power to act.
- **Faces stay on the phone.** Apartment videos are blurred on the phone before upload; raw video never leaves it.
- **Allowed data only.** Follow data-sources/AVOID.md, and read each plugged-in tool's licence before adding it.

## How we prove it works

- **Ordinary tests for fixed logic.** No wheelchair route uses a station with a broken elevator; no action runs without approval or a permission.
- **Tests with the answer built in.** Fake users watching known buildings, injected street closures, planted mistakes the checker must catch.
- **Later city data grades us.** Replay past hearing notices: would the warning have arrived in time, and how early?
- **A little human judgement.** Each team rates about 50 examples by hand to check an AI grader. About 5 hours in total.
- **One live day.** Run the whole app for about 24 hours on live city data and record speed, cost and what broke.

## The demo

![Demo timeline](images/demo.svg)

## Order of work

1. **Specs.** Each team's spec pull request is merged. The owner pushes the shared code and starts the recorder.
2. **Build on your laptop.** Every team builds with saved sample data and fake versions of other teams' tools.
3. **Put it together.** The shared server goes up and the flows between teams run end to end.
4. **Live day.** About 24 hours on live city data. Fix what breaks.
5. **Demo.** Three minutes on recorded city history, ending with live-day numbers. The owner posts dates on the Progress board issue.

## Words you'll see

- **Check a claim.** Our product: send a report, get back a state, sources and a published score.
- **Report.** One person's or agent's claim about a building, station or street, keyed to a city ID.
- **Report state.** Where a report stands: submitted, checking, verified, contradicted, unverifiable, expired or flagged.
- **Verification.** The result of checking one report: the sources used, their "as of" times, the state and the score.
- **Official status.** Whether the city's own data agrees with, disagrees with or is silent on a report.
- **Verify handler.** A team's check for one report kind, a plain function run in E2B with saved inputs.
- **Replay set.** About 150 to 200 reports with known right answers, used to score every check.
- **Replay score.** How often a check gets the right answer on the replay set (precision and recall per state).
- **Replayed.** A label on reports seeded from official history, so nobody mistakes them for live reports.
- **Card shell.** The owner's 3D and map card that every team's layers sit in.
- **Card layer.** One team's drawing on the card shell, such as the station layer or heat by floor.
- **App-only tool.** A tool only the card can call, never the AI, such as report_confirm.
- **BIN.** Building Identification Number, the city's ID for one building.
- **LION segment.** The city's ID for one stretch of street.
- **Agent.** An AI program that takes steps toward a goal (look things up, plan, draft) rather than only answering one question.
- **Platform.** The shared app, data and rules that every module, including contributed ones, plugs into.
- **Upstream MCP server.** An existing open MCP server (for example BetaNYC's) that we call as a tool instead of rebuilding it.
- **Manifest.** A module's manifest.json: what it does, its data sources and terms, and the functions it offers or calls.
- **Module.** One team's or contributor's folder of code inside the shared app.
- **Spec / spec PR.** Your team's plan, submitted as a pull request. Merged means approved, and the bot checks your code against it.
- **Recorder.** A scheduled job that saves NYC data and notices what changed since last time.
- **City memory.** The recorder's history for each building, line and block, so the app knows what is new and what is unusual.
- **Matcher.** Works out which people a change affects, by their building, station, street or group.
- **Lease record.** Home & Housing's two-year record of a building, built before you sign, with every line linked to a city record.
- **Owner portfolio.** Buildings linked by the company name and business address on HPD registrations. Labelled “linked by registration”; private names are never shown.
- **Vendor fleet.** Food-cart vendors who opt in; one plan spreads them across the day's events so no two chase the same crowd.
- **Check-in.** A building group's buddy check during a weather warning. Only “reached” or “not reached” is stored.
- **Latest departure.** enRoute's answer to “how late can I leave and still get home tonight?”
- **Planned work.** Subway work the MTA schedules ahead, mostly overnight and on weekends, published as a timetable file.
- **PLUTO.** NYC's land-use dataset, used to compare a building with similar buildings.
- **After-hours variance.** A permit for construction outside normal hours, such as weekend mornings.
- **FloodNet.** Street flood sensors around NYC; their history shows which streets flood first.
- **Slip ledger.** enRoute's record of every time an elevator's promised return date moved.
- **Daily brief.** One short morning summary with every team's updates and a “What I did for you” section.
- **Fact checker.** Part of the brief. Checks every number and date against the city record before anyone sees it.
- **Approval ledger.** Where every action is checked against permissions, approved or asked about, with a receipt and Undo.
- **Standing permission.** A rule a person makes once, such as “add hearing reminders to my calendar without asking”. It expires (30 days by default) and no AI can create or widen one.
- **Undo window / kill switch.** How long an automatic action can be undone (24 hours by default), and the switch that pauses all automatic actions.
- **MCP App.** An official add-on to MCP that shows our cards inside your own Claude or ChatGPT. The AI can suggest; only the person approves.
- **Plan version.** Each change to a group plan gets a new version, and everyone approves the same version.
- **Building group.** A Borough Buddy group of tenants in one building, used to agree on things like pooling heat logs.
- **Playbook.** A written, tested set of steps for one city process, such as preparing for a hearing.
- **Card.** One item shown to a person: what happened, why it matters to them, what the agent did or suggests.
- **Fixture / replay / stub.** Saved real data for tests, playing it back as if live, and a fake version of another team's tool.
- **Connections table.** The one list in SHARED.md of every function and event between teams.
- **Trip Watch / step-free.** Re-checks saved trips and re-plans them; step-free means no stairs.
- **Never Default.** Warnings before city hearings, so people don't lose by not showing up.
- **Heat case file.** Indoor temperature logs checked hourly against NYC's heat law, ready as evidence.
- **OATH / HPD / DOB.** NYC's hearings office, housing agency and Department of Buildings.
- **BBL / BIN.** NYC's ID numbers for a property lot and for a building.
- **New Brunswick test region.** Builders are at Rutgers, so Borough Buddy simulates meetups there. The product targets NYC.
- **Live day.** The one day the whole app runs on live city data, to measure it for real.
- **Progress board.** A GitHub issue where the bot tracks each team and the owner posts dates.

## Where to read more

| File | What it holds |
|---|---|
| `TLDR.md` | This guide, for reading on GitHub. |
| `README.md` | How to turn your team's spec into your pull request. |
| `PLATFORM.md` | Why an everything-NYC platform, what plugs in, and the “Claude can't do this” test. |
| `enroute.md, borough-buddy.md, food-carts.md, first-arrival.md` | Each team's spec, about 10 minutes to read. |
| `appendix/` | Full details for each team: data tables, edge cases, tests. |
| `SHARED.md` | The fixed connections, architecture, AWS accounts and costs. |
| `INTEGRATION.md` | The demo script, who calls whom, cost and hours. |
| `images/` | Every diagram here as SVG and PNG, free to reuse. |
