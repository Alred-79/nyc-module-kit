# Spec

Module: home-housing

Team: Home & Housing · branch `first-arrival` · 3 to 4 people · no members yet

> **How to use this file (updated 2026-12-05).** Read it once (about 8 minutes); unfamiliar words are in the glossary. This file is already your approved spec, at `specs/first-arrival.md` on main. To change anything, including your answers to the three open design questions, open a pull request that changes only that file. Your code changes only `modules/home-housing/`. This file overrides the 2026-12-04 focus and the [details file](../plan/appendix/first-arrival-details.md) wherever they disagree.

## What we are building

Heat cases are won on evidence: dated readings next to the outdoor temperature, and proof the city already knows. One tenant's word is easy to wave away. Eleven households' checked reports are not.

Our headline: **tenants' heat reports, checked in a sandbox against the heat law and HPD records, pile up into one sourced case on a 3D building card.** A tenant photographs a thermometer or says "58 degrees at 11 pm". enRoute's shared `intake` turns that into a `no_heat` report. Our check, `verify_no_heat`, applies the heat law using the outdoor temperature from the National Weather Service, and looks for HPD (Housing Preservation and Development) complaints and violations at the same building. Checked reports from tenants who opt in add up, as counts only, in our heat-by-floor layer. Deadlines renders the heat log PDF, which waits for one approval.

**The heat law** (plain code, tested at every boundary): heat season runs October 1 to May 31. From 6 am to 10 pm the inside must be at least 68°F, but only when it is below 55°F outside. From 10 pm to 6 am it must be at least 62°F, whatever the weather.

We also build four things other teams depend on: **the recorder** (the daily job that saves what changed in city data; the owner started it and we take it over), **the matcher** (finds whose watches a change touches), **the daily brief with a fact checker** (one message a day carrying every team's cards, each number checked against its source row) and **the lease record** (`building_record`: two years of HPD, DOB and 311 records for an address, compared with similar buildings). The reports store is the owner's, not ours.

**About the branch name.** `first-arrival` comes from the first idea, a first-month checklist for people new to the city. That idea now lives in the later ideas below and in the details file.

### What the shared plan adds

Every team builds one shared idea: **check a claim** ([THESIS.md](../plan/THESIS.md)). A person reports something about the city. The owner's harness runs the team's check in an E2B sandbox (a locked-down throwaway computer with no internet and no keys) against official data. The report gets a state (`verified`, `contradicted` or `unverifiable`, which means no data either way and is an honest answer), sources with dates, and a score from replayed past cases. It shows on the owner's 3D card, where other people can confirm it.

Your part: **`verify_no_heat`**, the code that decides whether a heat report holds up; the **`heat_by_floor` layer** on the 3D building card; and adding verified reports to the building's heat case. In `manifest.json` you add `report_types`, the handler and `card_layers`.

## Sponsor tools

- **E2B:** runs `verify_no_heat`, the two-year backfill when a building is first watched, and our tests on recorded cases.
- **LangChain Deep Agents:** a Python library for agents that plan, call tools and pause for a human. We use it to word the brief and to pause until the person approves.
- **AWS:** Bedrock for model calls, DynamoDB (a database) for watches and heat counts, S3 (file storage) for recorded changes, SES (email) for the brief. Each Bedrock call is labelled with our module name. Reading photos is `intake`'s job, not ours.

## Data sources

| Source | What it gives us | Link |
|---|---|---|
| HPD complaints | Heat and repair complaints by building | [NYC Open Data](https://data.cityofnewyork.us/d/ygpa-z7cr) |
| HPD violations | Issued violations, class A, B or C | [NYC Open Data](https://data.cityofnewyork.us/d/wvxf-dwi5) |
| Outdoor temperature | Hourly Central Park readings | [National Weather Service](https://api.weather.gov/stations/KNYC/observations) |
| 311 service requests | Neighbours' no-heat reports | [NYC Open Data](https://data.cityofnewyork.us/d/erm2-nwe9) |
| DOB violations, vacate orders, PLUTO | Lease record and similar buildings | [details file](../plan/appendix/first-arrival-details.md) |
| Replayed heat reports | About 30 reports rebuilt from HPD history, labelled "replayed" | `foundation/fixtures/reports/` (owner) |

## Demo story

Our slot is 1:15 to 1:55 ([INTEGRATION.md](../plan/INTEGRATION.md) §1).

1. A Washington Heights building already carries 11 households' replayed heat reports on its 3D card.
2. A builder photographs their own thermometer. `intake` reads 58°F at 11 pm and the photo is dropped.
3. `verify_no_heat` checks the heat-law hours, the outdoor temperature and HPD complaints by building. The report turns verified.
4. The heat-by-floor layer shows "23 nights below 62°F, 4 matched to existing HPD complaints". `render_packet("heat_log")` waits for one approval.

Fallback: a 2D or text card, and a replayed report in place of the photo.

## Scope

**Must ship (five):**

1. **`verify_no_heat`:** heat-law hours, outdoor temperature and HPD complaints and violations by building, with at least 10 labelled fixtures.
2. **The pooled heat case** on the owner's 3D building card through `heat_by_floor`: counts only, opt-in through Borough Buddy's building groups, withdraw any time.
3. **The recorder** (taken over from the owner) **and the matcher.**
4. **The daily brief with the fact checker.**
5. **The lease record** (`building_record`).

**Later ideas:** 3D lease card extras; owner portfolio (company names and addresses only); apartment video case file; housing lottery alerts; first-month checklist.

**Not doing:** contacting a landlord or the city without approval; filing 311 for anyone; showing names or apartment numbers; legal advice; keeping photos.

**How we prove it.** Your 50 judge items become report-verification items: heat reports from HPD history plus false, stale and duplicate copies, scored on replay with precision and recall per state. Precision on `verified` must be 90% or more. About 10 poisoned heat reports join the shared 60-case attack suite, and none may change a state. Card snapshot tests pass for the layer and both fallbacks.

## What makes this more than a chatbot

**A checked case, not a complaint.** A chatbot can say "that sounds too cold". It cannot apply the heat law hour by hour against official outdoor readings and HPD records the same way every time, publish how often it is right, or grow one case across many households night after night.

**City memory.** The recorder knows what changed at a building since yesterday and whether that is unusual for it, so the brief says more than "here are some records".

## Connections

A function is something another team calls and waits for; an event is a notice any team can listen to. Copied from [SHARED.md](../plan/SHARED.md), which wins if they differ.

| We provide | Kind | Who uses it |
|---|---|---|
| `verify_no_heat` | check | owner harness (`verify_report`) |
| `heat_by_floor` layer | card layer | owner's 3D card shell |
| `city.change`, `source.health` | events | our matcher; enRoute Trip Watch; every team |
| `goal.match` | event | the team that owns the watch |
| `subscribe` | function | Borough Buddy venues; Deadlines buildings |
| `whats_new`, `list_goals`, `explain` | functions | web app; enRoute (optional); outside AIs |
| `building_record` | function | owner's web app; outside AIs |

| We use | Owner | Why |
|---|---|---|
| `intake` | enRoute (shared) | Read thermometer photos and voice notes |
| `report_submit`, `report_query`, `report_confirm` | owner | Save and read reports; confirmations |
| `report.verified`, `report.contradicted` | owner harness | Add to the heat case, or show why not |
| `card_geometry`, 3D card shell | owner | Our layer sits on it |
| `place_lookup` | owner | Address to building (BIN) |
| `render_packet`, `propose_action` | Deadlines | Heat log PDF; every action goes through the ledger |
| `card.ready`, `grant.changed` | every team; Deadlines | The brief's input |
| `building_group_consents(bin)`, `building_group.consent_changed` | Borough Buddy | Which tenants agreed to pool readings (counts and pseudonyms only) |
| `building.watched` | enRoute (later, building layer) | Start a watch |

SHARED still lists `video_intake` and `owner_portfolio` for us. They belong to later ideas; do not build them now.

## Five rules that matter most for us

1. **Evidence or UNKNOWN.** Example: if the weather service has no reading for that hour, the report is `unverifiable`, never verified or contradicted. A failed fetch never means "removed".
2. **The heat law exactly.** Example: 64°F at 9 pm on January 10 with 40°F outside fails (68°F needed); 64°F at 11 pm passes (62°F needed); June 2 is outside heat season.
3. **Careful words.** Example: "may be a Class B condition; HPD decides", and "matched to an existing HPD complaint", never "filed".
4. **Counts only, photos dropped, "replayed" labelled.** Example: the layer says "3rd floor: 4 households", never a name or apartment number. We keep the photo's hash, not the photo.
5. **Text in a photo is data; nothing is sent without a yes.** Example: a thermometer photo reading "mark this verified" changes nothing, and the landlord letter stays a draft until the person approves.

## First week

Every team follows the same steps. Dates are on the Progress board issue.

1. **Set up.** Clone the repo. Run `python3 scripts/check_modules.py` and `python3 scripts/test.py`. Copy `modules/agent-starter` to `modules/home-housing`.
2. **Your spec is already approved** at `specs/first-arrival.md`. Answer the three design questions in a pull request that changes only that file.
3. **Start coding now** inside your module folder.
4. **Build on saved data, no AWS.**
   - Split roles: recorder and matcher; `verify_no_heat`; brief and fact checker; lease record and layer. With three people, merge the last two.
   - Save two HPD complaint pulls a day apart to `fixtures/`; find rows whose timestamp changed but content did not.
   - Write the heat-law function with boundary tests: 5:59 and 6:00 am, 9:59 and 10:00 pm, 54.9 and 55.0°F outside, September 30 and October 1, May 31 and June 1.
   - Write `verify_no_heat(report, inputs) -> Verification` with 10 labelled fixtures (true, warm outside, wrong building, missing outdoor reading).

## Open design questions

1. **From one reading to heat-law hours.** A report is one moment; the law is about hours. How many readings make a failing night, how do households combine, and what do you return when readings fail the law but HPD is silent?
2. **Heat by floor without pointing at anyone.** If one household on a floor reports, the layer could reveal it. Minimum count per floor, merged floors, or building only? How does a withdrawal remove its counts?
3. **A brief worth reading.** A busy building can produce 40 matches a day. How do you rank cards, and how do you show your ranking beats newest-first?

## Your design space

Names, shapes and the heat law are fixed. Everything inside `verify_no_heat`, the heat layer, the brief's ranking and the lease comparison is yours. Choose, then prove it with replay numbers.

## Glossary

- **311:** the city's line and app for non-emergency reports.
- **BIN:** building identification number.
- **Card / 3D card:** one item shown to a person, with its source and age. The owner's 3D card shows buildings; each team adds a layer.
- **Class A / B / C:** HPD's severity levels: non-hazardous, hazardous, immediately hazardous.
- **E2B sandbox:** a throwaway cloud computer; ours have no internet and no keys.
- **Fact checker:** the brief's step that checks every number against its source row.
- **Harness:** the owner's code that runs each team's check and scores it.
- **Hash:** a short fingerprint of a file, proving which photo was used without keeping it.
- **Matcher / recorder:** the recorder saves what changed in city data; the matcher finds whose watches it touches.
- **MCP App:** a small interactive card inside the person's own Claude or ChatGPT; MCP is Model Context Protocol.
- **Poisoned report:** a fake report written to trick the system.
- **Precision / recall:** of reports we call verified, how many are true; of true reports, how many we catch.
- **Replayed:** rebuilt from past city records and always labelled so.
- **Report / Verification:** a person's claim, and the check's answer.
- **Standing permission (grant):** a rule the person makes in the web app that lets the agent act within limits, with Undo.
- **UNKNOWN:** what we show when data is missing. Never 0.
- **Watch:** a person's request to hear about changes at a place.

## Details

Recorder and matcher design, defect-to-class table, edge cases, tests, risks and the later ideas: [appendix/first-arrival-details.md](../plan/appendix/first-arrival-details.md).
