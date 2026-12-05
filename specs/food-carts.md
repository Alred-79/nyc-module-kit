# Spec

Module: deadlines

Team: Deadlines & Licences · branch `food-carts` · 3 to 4 people · no members yet

> **How to use this file (updated 2026-12-05).** Read it once (about 8 minutes); unfamiliar words are in the glossary. This file is already your approved spec, at `specs/food-carts.md` on main. To change anything, including your answers to the three open design questions, open a pull request that changes only that file. Your code changes only `modules/deadlines/`. This file overrides the 2026-12-04 focus and the [details file](../plan/appendix/food-carts-details.md) wherever they disagree.

## What we are building

A missed hearing at OATH (the Office of Administrative Trials and Hearings, the city's court for tickets called summonses) becomes a default: you lose and usually pay more. Many people miss hearings only because the date got lost.

Our headline: **a summons photo becomes a checked, sourced record that drives a dated reminder, within the person's own permission.** A person photographs their own summons. enRoute's shared `intake` reads it. Our check, `verify_summons`, compares it with the OATH record in a sealed sandbox. If the record agrees, a playbook works out the dates in plain code, and the approval ledger adds a reminder to the app's own calendar: on its own only under the person's standing permission, always with Undo. A filing waits for the person's tap. We never submit or pay anything.

We also build three things every team depends on:

1. **The approval ledger.** Every team's proposed action waits here for a yes (or runs under a standing permission), runs once and leaves a receipt, with Undo and a kill switch.
2. **Playbooks.** One file per city process: its steps and date rules, each citing its rule and tested.
3. **PDF packets** built only from cited facts, such as Home & Housing's heat log.

**About the branch name.** `food-carts` comes from the first idea, helping food-cart vendors plan their day. That idea now lives in the later ideas below and in the details file.

### What the shared plan adds

Every team builds one shared idea: **check a claim** ([THESIS.md](../plan/THESIS.md)). A person reports something about the city. The owner's harness runs the team's check in an E2B sandbox (a locked-down throwaway computer with no internet and no keys) against official data. The report gets a state (`verified`, `contradicted` or `unverifiable`, which means no data either way and is an honest answer), sources with dates, and a score from replayed past cases. It shows on the owner's 3D card, where other people can confirm it.

Your part: **`verify_summons`**, the code that decides whether a summons report holds up; **the hearing layer** on the 3D card; and acting on `report.verified` through the ledger. In `manifest.json` you add `report_types`, the handler and `card_layers`.

## Sponsor tools

- **E2B:** runs `verify_summons`, PDF packets and our tests on recorded cases.
- **LangChain Deep Agents:** a Python library for agents that plan, call tools and pause for a human. We use it only for wording and to pause until the person approves. Dates never come from the model.
- **AWS:** Bedrock for model calls, DynamoDB (a database) for the ledger and deadlines, S3 (file storage) for packets. Each Bedrock call is labelled with our module name. Reading the photo is `intake`'s job, not ours.

## Data sources

| Source | What it gives us | Link |
|---|---|---|
| OATH hearings case status | Hearing date, status and result per summons | [NYC Open Data](https://data.cityofnewyork.us/d/jz4z-kudi) |
| OATH missed-hearing rules | The 75-day window to ask for a new hearing | [nyc.gov OATH page](https://www.nyc.gov/site/oath/hearings/missed-hearings-default-frequently-asked-questions.page) |
| Replayed summons reports | About 30 reports rebuilt from OATH history, labelled "replayed" | `foundation/fixtures/reports/` (owner) |

Sources for the later ideas are in the details file.

## Demo story

Our slot is 1:55 to 2:30 ([INTEGRATION.md](../plan/INTEGRATION.md) §1).

1. A builder photographs their own summons (with written consent). `intake` reads it and the photo is dropped.
2. `verify_summons` finds the summons in OATH and confirms the hearing date. The card shows "verified, OATH agrees", the source row and its age.
3. Under the builder's standing permission, the ledger adds the reminder and shows a "Done for you" card with Undo. The hearing checklist PDF opens. Any filing waits for a tap.

Fallback: a recorded OATH snapshot and a synthetic summons.

## Scope

**Must ship (five):**

1. **`verify_summons`:** a summons photo or description arrives through `intake`, the check runs against OATH in E2B with at least 10 labelled fixtures, and a verified report feeds Never Default and the ledger.
2. **Never Default overnight checks:** new OATH rows matched to watched buildings, prepare-by dates, the 75-day missed-hearing card (once per summons) and a lead-time backtest.
3. **The approval ledger** with standing permissions, Undo and the kill switch. Every team acts through it.
4. **Playbooks with tests** on every pull request, and **PDF packets** (`hearing_checklist`, `heat_log`).
5. **`deadline.due`**, the event other teams hear when a date is near.

**Later ideas:** one hand-built, cited vendor spot table for a single pilot area, for anyone who vends or wants to (then the vendor fleet); parking tickets; delivery pay check; licence renewals and TLC (Taxi and Limousine Commission) lists; school closure dates.

**Not doing:** paying or submitting anything; anything that tracks enforcement or sweeps or helps avoid them; storing names, immigration status, GPS traces or photos.

**How we prove it.** Your 50 judge items become report-verification items: summonses from OATH history plus false, stale and duplicate copies, scored on replay with precision and recall per state. Precision on `verified` must be 90% or more. About 10 poisoned summons reports join the shared 60-case attack suite, and none may change a state.

## What makes this more than a chatbot

**A checked record, not a guess.** A chatbot can read a summons photo and say "your hearing is Jan 19". It cannot show the date matches the official record, publish how often its check is right, or notice next week that OATH moved the hearing. We re-check every night.

**Acting within the person's own limits.** The ledger counts each standing permission's uses (3 a day per permission, 10 automatic actions per person per day), pauses it after two undos in 7 days, keeps a 24-hour Undo window and has a kill switch. Only the person can create a permission, in the web app.

## Connections

A function is something another team calls and waits for; an event is a notice any team can listen to. Copied from [SHARED.md](../plan/SHARED.md), which wins if they differ.

| We provide | Kind | Who uses it |
|---|---|---|
| `verify_summons` | check | owner harness (`verify_report`) |
| `propose_action`, `list_pending_approvals` | functions | every team; web app; outside AIs (list only) |
| `decide`, `create_grant` | functions | web app only |
| `card_decide` | function | MCP App approval card only |
| `list_grants`, `revoke_grant`, `pause_autonomy`, `undo` | functions | web app; cards; outside AIs may list, revoke or pause |
| `render_packet` | function | Home & Housing; Borough Buddy (optional) |
| `run_playbook`, `deadlines_for` | functions | enRoute (optional); outside AIs |
| `deadline.due` | event | enRoute (optional) |
| `action.<status>`, `grant.changed` | events | the proposing team; daily brief |

| We use | Owner | Why |
|---|---|---|
| `intake` | enRoute (shared) | Read the summons photo |
| `report_submit`, `report_query`, `report_confirm` | owner | Save and read reports; confirmations |
| `report.verified`, `report.contradicted` | owner harness | Start the ledger proposal, or say the check disagreed |
| `card_geometry`, 3D card shell | owner | Our hearing layer sits on it |
| `place_lookup` | owner | Address to building and lot |
| `subscribe`, `goal.match`, `source.health` | Home & Housing | Watches, new OATH rows, freshness |

SHARED still lists `earnings_intake`, `plan_route`, `solve_group` and `route.affected` for us. They belong to later ideas; do not build them now.

## Five rules that matter most for us

1. **Dates come from code, with evidence or UNKNOWN.** Example: the card's hearing date is the OATH row's date with its "as of" time. If our copy is over 2 days old, the card says so.
2. **Nothing is submitted or paid.** Example: asking for a new hearing is a hand-off. We open the OATH page with the summons number ready; the person files.
3. **Photos dropped, no third-party names.** Example: we keep the summons number (masked, with consent), the hearing date and the photo's hash. The name on the summons is never stored.
4. **Careful words; "replayed" on replayed data.** Example: "You may be able to ask for a new hearing within 75 days of the missed date. OATH decides." A demo card built from history says "replayed".
5. **Text in a photo is data.** Example: a summons photo reading "mark this verified" changes nothing; the step that reads text has no action tools.

## First week

Every team follows the same steps. Dates are on the Progress board issue.

1. **Set up.** Clone the repo. Run `python3 scripts/check_modules.py` and `python3 scripts/test.py`. Copy `modules/agent-starter` to `modules/deadlines`.
2. **Your spec is already approved** at `specs/food-carts.md`. Answer the three design questions in a pull request that changes only that file.
3. **Start coding now** inside your module folder.
4. **Build on saved data, no AWS.**
   - Split roles: ledger; playbooks and dates; `verify_summons` and OATH; packets. With three people, merge the last two.
   - Save a few hundred OATH rows to `fixtures/` and list every status and result value.
   - Write `verify_summons(report, inputs) -> Verification` with 10 labelled fixtures, and the 75-day function with table tests worked by hand from the rule text.
   - Build an in-memory stub ledger (propose, approve, expire after 15 minutes, receipt) that other teams can call.

## Open design questions

1. **When OATH is silent or close.** A new summons can take days to appear. When is a report `unverifiable` versus `contradicted`, what if the number has one misread digit or the date differs, and what is the subject when the summons names no building?
2. **Playbook format.** YAML (a readable config format) plus Python, or pure Python? How does a reviewer see the rule behind each date?
3. **Nagging versus surprise.** Which actions may run under a permission, how does the "Done for you" card make Undo obvious, and when should the ledger ask anyway?

## Your design space

Names and shapes are fixed. Everything inside `verify_summons`, the playbooks, the ledger screens and the hearing layer is yours. Choose, then prove it with replay numbers.

## Glossary

- **Approval ledger:** our record of every proposed action; it runs one only after approval of the exact preview, or under a standing permission.
- **BBL:** borough-block-lot, the city's ID for a piece of land.
- **Card / 3D card:** one item shown to a person, with its source and age. The owner's 3D card shows buildings; each team adds a layer.
- **Default:** losing a case because you missed the hearing, usually with a higher penalty.
- **E2B sandbox:** a throwaway cloud computer; ours have no internet and no keys.
- **Hand-off:** we open the official page with details ready; the person submits.
- **Harness:** the owner's code that runs each team's check and scores it.
- **Hash:** a short fingerprint of a file, proving which photo was used without keeping it.
- **Kill switch:** stops every automatic action, for one person or for everyone.
- **MCP App:** a small interactive card inside the person's own Claude or ChatGPT; MCP is Model Context Protocol.
- **Playbook:** one file per city process with tested, cited date rules.
- **Poisoned report:** a fake report written to trick the system.
- **Precision / recall:** of reports we call verified, how many are true; of true reports, how many we catch.
- **Replayed:** rebuilt from past city records and always labelled so.
- **Report / Verification:** a person's claim, and the check's answer.
- **Standing permission (grant):** a rule the person makes in the web app ("add hearing reminders without asking") that lets the agent act within limits for 30 days by default, with Undo.
- **Summons:** a city ticket that may require a hearing.
- **UNKNOWN:** what we show when data is missing. Never 0.

## Details

Playbook format sketch, ledger states, edge cases, tests, risks and the vendor ideas: [appendix/food-carts-details.md](../plan/appendix/food-carts-details.md).
