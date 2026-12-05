# Deadlines & Licences: details appendix

> This is the long version of [food-carts.md](../food-carts.md), the readable spec the team submits as `specs/food-carts.md`. Read that first. If the two ever disagree, the main spec wins.
>
> **Thesis update 2026-12-05 (overrides everything below).** The main spec now follows "check a claim" ([THESIS.md](../THESIS.md)). Must ship: `verify_summons`, Never Default, the ledger, playbooks and packets, `deadline.due`. The vendor table, vendor fleet, pay check and earnings intake are later ideas; photos are read by enRoute's shared `intake`, dropped after parsing, and only a hash is kept. Our demo slot is 1:55 to 2:30. Sections marked "later idea" below are kept for reference only.
>
> **Ownership moves applied 2026-12-04 (owner decisions).** (1) Deadlines would own **earnings-screenshot intake** for the delivery pay check, which was enRoute's; since 2026-12-05 the pay check is a later idea, and reading the summons photo goes through enRoute's shared `intake`. (2) The owner now provides the **address lookup and place graph** (`place_lookup`, in `foundation/`), the **web app shell** and the **MCP server**, which were enRoute's and Borough Buddy's. Teams plug their screens and tools into them. Everything else is as planned.

Module: deadlines
Team: Deadlines & Licences (branch `food-carts`, 3–4 fellows)

> FIXED items come from [SHARED.md](SHARED.md); everything else is a suggested approach your team may change.

Data facts below were checked against NYC Open Data and official city pages on 2026-12-04 unless another date is given. Re-check any fact before it appears on a slide (INTEGRATION §7).

> **Focus update (2026-12-05, replaces the 2026-12-04 focus). Overrides the feature lists below.** Check a claim: a person's summons report is checked against OATH in a sealed sandbox, and a verified report drives a dated reminder through the approval ledger every team acts through.
>
> - **Signatures:** **`verify_summons` (a checked record, not a guess).** The owner's harness runs our check in E2B against OATH; the report becomes `verified`, `contradicted` or `unverifiable`, with sources and a replay score. **Standing permissions (bounded autonomy with receipts and Undo).** A verified report starts a ledger proposal that runs on its own only under the person's standing permission, always with Undo and a kill switch.
> - **Must ship:** (1) `verify_summons`: summons photo through enRoute's shared `intake`, OATH check in E2B, a verified report feeds Never Default and the ledger; (2) Never Default with the 75-day missed-hearing card and the lead-time backtest; (3) the approval ledger with standing permissions, Undo and the kill switch; (4) playbooks with tests on every pull request, plus PDF packets (`hearing_checklist`, `heat_log`); (5) the `deadline.due` event.
> - **Later ideas:** one hand-built, cited vendor spot table for a single pilot area (then the vendor fleet and day planner, the team's original idea); parking tickets; delivery-worker pay check with `earnings_intake`; licence renewals and TLC to-do lists; school closure dates; testimony packet for Protect My Block. Nothing that tracks enforcement or sweeps.
> - Full reasoning: [FOCUS.md](../FOCUS.md). The platform, the "Claude can't do this" standard and the standout use cases: [PLATFORM.md](../PLATFORM.md).

## What we are building

New Yorkers lose money to dates more often than to rules. A missed OATH hearing becomes a default with a higher penalty. A parking ticket left unanswered picks up late fees and eventually goes into judgment. A DCWP licence lapses. A TLC application sits "Incomplete" because one item is missing. A delivery worker cannot tell whether a week's pay met the city minimum. A vendor cannot tell which blocks the rules allow and which have customers today.

`deadlines` is the part of the shared NYC agent that watches those dates and turns each one into a prepared next step the person approves: a calendar event, a checklist, an evidence PDF, or the official page opened with details filled in. It **never submits anything to a government system, never pays anything and never acts without an approval** (FIXED, SHARED §6 tiers).

We also own three pieces every team uses (FIXED ownership, SHARED §2):

1. **Playbooks and evals.** Tested NYC procedures: deadline math in plain code, cited rules, eval cases that run on every PR.
2. **The approval ledger.** The one place any team's draft becomes an action: draft → hash → preview → approve (15 minutes) → execute once → receipt → optional undo.
3. **Evidence packets.** `render_packet` builds PDFs from cited facts in an E2B sandbox.

Every card says "Unofficial summary of public records". We write "you may qualify", never "you are eligible", "safe", "legal to park" or "live" (SHARED rule 7).

## Sponsor tools

| Sponsor | What we use it for | Why it earns its place |
|---|---|---|
| **LangChain Deep Agents** | Open-ended steps only: `llm` playbook steps (plain-language charge explanations, packet narrative, TLC free-text mapping). Runs that must wait for a person pause with `interrupt_on` and a checkpointer (`DynamoDBSaver` from `langgraph-checkpoint-aws` in the cloud, SQLite or in-memory locally); the `Action` keeps the run's `thread_id` | Runs wait on humans for minutes or days. Date math, eligibility windows and pay math are **plain code with tests**, never an agent |
| **E2B** (runs in E2B's cloud, called by API) | (1) Render PDF packets from facts. (2) Run the playbook eval suite and replays. (3) Heavy one-off work such as backfills | Packet templates and eval replays run heavy native tools and model-written code away from our service and keys. Nothing that touches a user's account runs in E2B |
| **AWS** | Bedrock for every model call (our own tagged inference profile); DynamoDB for the ledger, deadlines and checkpoints; S3 for packets and run traces; SES only through the shared brief; the shared EC2 service | One bill under the budget, IAM instead of keys, per-module cost tags (SHARED §9–10) |

Step Functions, Lambda and an EventBridge bus are **not needed** (stretch only, SHARED §5.4): the ledger plus interrupts already give durable, hash-bound pauses.

## Data sources

All NYC Open Data (Socrata) unless noted. We use the shared app token, follow `data-sources/AVOID.md`, and drop third-party names when data is read in (SHARED rule 4).

| ID | Dataset | We use | Freshness (2026-12-04) | Pitfalls already found |
|---|---|---|---|---|
| `jz4z-kudi` | OATH Hearings Division Case Status | Hearing date, status and result for summonses on a watched BBL | Daily | Drop `respondent_last_name`. Max `violation_date` is 5201-05-12 (junk year); 147 rows have `hearing_date` after 2030. Block/lot filled 98–99% for Sanitation, DOB and FDNY, 59% for DEP, 43% for NYPD, 5% for DOT. Borough is a NAME; block is 5 digits, lot 4 digits. 127,988 future NEW ISSUANCE rows |
| `nc67-uf89` | Open Parking and Camera Violations | Tickets on the user's own plate (consent) | Daily; tickets appear about 7 days after issue | `issue_date` is MM/DD/YYYY text. The lag eats about a week of the dispute window. Large queries sometimes return service-unavailable. Not on the recorder list: query only consented plates |
| `w7w3-xahh` | DCWP Issued Licenses | Licence expiry (shops, vendors, pedicab, tow) | Weekly (2026-11-27) | Max `lic_expir_dd` 2100-12-18 (junk). Categories include General Vendor (2,625) and Stoop Line Stand (2,873) |
| `ptev-4hud` | DCWP License Applications | Application status changes | Daily | Statuses include Additional Info Requested (1,092), FRU AIR Requested (98), TOL Issued (215; a temporary operating letter with its own expiry) |
| `dpec-ucu7` | TLC New Driver Application Status | Applicant to-do list (`app_no` is sensitive) | Daily | Six requirement fields (Complete, Needed, Not Applicable). `other_requirements` is free text, 8 distinct values seen, e.g. "Fingerprints needed; Copy of DMV license needed". Incomplete 2,514, Approved 508 |
| `tvpp-9vvx` | Permitted Event Information | Vendor demand signal | Daily | Past events drop out; the recorder archives them |
| `w3wp-dpdi` | Parks events | Vendor demand signal | Varies | |
| `i6b5-j7bu` | Street closures (construction) | Vendor re-plans | Weekly (2026-11-30) | Work periods run to 2027-03-21 |
| `5wq4-mkjj` | MTA hourly subway ridership | Vendor demand by hour | 5–12 day lag | Typical-week pattern, not today's count |
| `cqsj-cfgu` | DOT pedestrian counts | Demand prior | A few counts a year | Sparse; calibration only |
| `6bgk-3dad`, `3h2n-5cm9` | ECB and DOB violations | Cross-check OATH | Daily | |
| `9s3h-dpkz`, `f8i8-k2gm` | SLA licences, SLA pending | Liquor licence renewal (stretch) | Daily | Drop `legalname` |
| `43nn-pn8j` | DOHMH restaurant inspections | Inspection prep (stretch) | Daily | |
| `6y5g-5hkj` | General Vendor waitlist | Context only | **Stale since 2023-08-03** | Has `applicant_name`; never read it |
| Web pages | DOE calendar (schools.nyc.gov/calendar) | School closure dates as ICS | Rarely changes | One HTML page per event; scrape those, not the PDF. Hash daily |
| Web/PDF (later idea) | DOHMH restricted streets for vendors | Vendor rules filter | Rarely | No dataset; we encode it by hand |
| Rules | OATH missed-hearing FAQ (48 RCNY 6-21(e)); DOF dispute-a-ticket page; 16 RCNY ch. 19 (DSNY penalties); vendor siting (Admin Code §17-315, DOHMH summary) | Cites inside playbooks | Checked by hand | Check each official page before use |
| Rules (later idea) | DCWP delivery worker minimum pay: rate page, worker-law FAQ, October 2026 update | `delivery-pay-check` rate table and wording | Accessed 2026-12-04; the rate page has no "last updated" date | $19.56/h (periods from Apr 1, 2024), $21.44 (Apr 1, 2025), $22.13 (Apr 1, 2026), before tips, per hour of trip time. Restaurant apps, and grocery apps from Jan 26, 2026; an all-apps rate is expected in early 2027. Re-check before every demo |
| Input (later idea) | Our own earnings-screenshot intake (moved from enRoute): one Bedrock vision call; the screenshot is never stored, only the numbers and their quoted text, 90-day time-to-live | Pay period, trip time, pay before tips, tips | Per upload | The worker's own statement, with `earnings*` consent. There is **no** DCWP pay dataset (searched 2026-12-04) |

The catalog has **no** mobile food vending permit or siting dataset (searched 2026-12-04). The rules table that decides which vendor spots pass is hand-built, one citation per rule.

## Why it matters and who it is for

| Persona | What hurts today | What we give them |
|---|---|---|
| **Hearing respondent** (small building owner, shop owner) | Sanitation and DOB summonses arrive by mail; a missed hearing becomes a default with a higher penalty | Never Default: a card weeks before the hearing, calendar draft, checklist, link to the official page |
| **Car owner** | A short dispute window, then late fees, then judgment | Ticket card with a countdown from the issue date, evidence checklist, DOF dispute link |
| **Licence holder** (shop, restaurant, vendor, tow, pedicab) | DCWP, SLA and DOHMH dates spread across agencies | One licence calendar with renewal checklists |
| **Vendor** (or would-be vendor) | Few sidewalks allow vending (a Public Advocate report in Dec 2025 put it under 20%; check before quoting); rules sit in PDFs | A day plan whose stops pass every cited rule, with travel times and re-plans when a block closes |
| **TLC driver applicant** | "Incomplete" with no clear list of what is missing | A to-do list from the six requirement fields plus the free text, ticking off as items clear |
| **Delivery worker** | Hard to check a pay statement against a minimum that changes each April and depends on the app's method | A pay check card with the gap against the published minimum for that period, the cited rule, and a hand-off to DCWP |
| **Parent** | School closure days and early dismissals | DOE calendar as ICS, plus a card when a date changes |

Fictional personas (for example "Rosa", a delivery worker) are used in scripts; demos use builders' own consented keys or synthetic data.

## Standout use cases

Each reads trigger → agent action → approval → outcome.

1. **Never Default (lead demo).** A new OATH row for a watched BBL with a hearing in five weeks → `oath-never-default` computes prep-by, hearing and (if missed) the request-new-hearing window in plain code; an `llm` step explains the charge with no tools; a check step confirms every date equals the code output → one card asks to approve a calendar event (D), a checklist PDF (L) and links to the OATH online-hearing and reschedule pages (H) → event appears in an app-created calendar, PDF saved, receipt logged. Undo removes the event.
2. **Missed hearing.** The result changes to a default → the card says a request for a new hearing may be possible within 75 days of the missed date, once per summons (48 RCNY 6-21(e); check the OATH page before use), with a countdown → approve a reminder and the OATH link → the person files it themselves.
3. **Tickets on your own plate.** A new OPCV row matches a consented plate → countdown from `issue_date`, not the date we saw it; the DOF penalty ladder (late fees at 30/60/90 days, judgment around 100 days) is shown only from the cited DOF page (**check the official page before use**) → approve a calendar draft, photo-evidence checklist and DOF dispute link. We never pay.
4. **Later idea: licence tracking.** `lic_expir_dd` falls within 90/60/30 days, or an application moves to "Additional Info Requested" → renewal checklist for that category → approve a reminder and the official link.
5. **Later idea: TLC applicant to-do.** A `dpec-ucu7` row changes for the person's `app_no` → the six fields and `other_requirements` become to-do items → approve a checklist PDF and calendar holds → items tick off as fields flip to Complete.
6. **Later idea: vendor day planner (SHARED flows 6 and 15).** Borough, day, hours, cart type → a fixed rules filter keeps only spots passing every encoded rule (no model decides legality) → demand scoring from events, Parks events and subway ridership → a route solver picks stops and windows using enRoute's `plan_route` → the vendor confirms. A map and timeline shows each stop's window, travel time and one-line reason ("passes 6 rules; Parks event 12–4 pm; subway exits busy 12–1 pm"); rejected spots can be shown greyed with the rule each failed. An injected closure on stop 3 → `route.affected` → plan v2 beside v1, stop 3 struck through → the vendor approves v2 or keeps v1. Nothing changes until they tap.
7. **Later idea: school dates.** DOE event pages → ICS file (L) or an app-created calendar (D) → a changed date becomes a card with an approval to update.
8. **Packets for other teams (flows 1 and 5).** Home & Housing or Borough Buddy calls `render_packet("heat_log" | "testimony")` → E2B renders from cited facts only → the ledger proposes a Gmail draft (D) → the person sends it from Gmail.
9. **Later idea: apartment evidence (flow 11).** Home & Housing calls `render_packet("apartment_evidence", facts)` with confirmed defects (timestamp, face-blurred still, possible class, code cite) and open HPD rows → PDF with one page per defect ("may be a Class B condition; HPD decides") → **one approval card, two ticked actions**: a 311/HPD hand-off with text prefilled (H) and a landlord Gmail draft with the packet (D).
10. **Later idea: delivery pay check (flow 14).** Rosa uploads a pay statement on our pay-check screen (plugged into the owner's web app) with `earnings*` consent → our earnings intake (one Bedrock vision call; screenshot never stored) returns pay period, trip minutes, pay before tips and tips, each with its quoted text → `delivery-pay-check` (rule steps only) picks the rate by period start, drops tips, and computes two floors: Standard (rate × trip hours) and Alternative (rate ÷ 0.6 × trip hours, $36.88/h at the Apr 2026 rate) → the card shows both floors and the gap to each:
    - below Standard: "your pay appears below the published minimum for this period under either method; DCWP decides";
    - between the floors: "appears below the published minimum only if your app uses the Alternative Method; DCWP decides";
    - at or above both: "appears at or above the published per-trip-hour minimum for this period". It never says the app followed the law, since one worker cannot check the aggregate test.
    → if there is a gap, one approval covers `render_packet("pay_gap")` (L) and a hand-off to the DCWP complaint page (H). The worker files it. We never contact the app.

## Features

**Demo day (2026-12-05):** `verify_summons` with at least 10 labelled fixtures; playbooks `oath-never-default` and `oath-missed-hearing` with tests; the ledger with standing permissions, Undo and the kill switch; `render_packet` templates `hearing_checklist` and `heat_log`; `deadline.due`.

**Earlier demo-day list (2026-12-04, now later ideas except the items above):** playbooks `oath-never-default`, `oath-missed-hearing`, `opcv-ticket-window`, `dcwp-licence-expiry`, `dcwp-application-air`, `tlc-app-todo`, `doe-calendar-watch`, `vendor-day`, `delivery-pay-check`; the ledger with all five tiers, 15-minute TTL, idempotent execution, receipts, undo and bundles; `render_packet` templates `hearing_checklist`, `heat_log`, `ticket_evidence`, `apartment_evidence`, `pay_gap`; the eval suite in E2B on every PR; the vendor planner for two boroughs with the v1/v2 timeline; replay of the recorded history plus one live day.

**Stretch:** SLA renewal; inspection prep; tow-risk warning (scofflaw list `qmh3-uvgq`); snow-day and bus-delay cards (`ez4e-fazm`); school admissions dates (check schools.nyc.gov for the current cycle); vendor rules for all five boroughs; vendor sales import; cards in Spanish, Chinese and Bengali; a weekly pay trend; the all-apps pay rate once DCWP publishes it; drag-to-reorder stops.

**Never building:** paying anything; submitting any form; showing where enforcement or sweeps happen; anything that helps someone avoid enforcement; storing immigration or permit status, names or GPS traces.

## What this module owns (FIXED)

From SHARED §5.3, §6, §7 and §8. Change only through the owner (rule 10).

| Tool | Returns | Access |
|---|---|---|
| `run_playbook(playbook_id, trigger, *, user_id, goal_id=None, now=None, dry_run=False)` | reply → {run_id, deadlines, action_ids, status} | token |
| `deadlines_for(user_id, *, keys=None, horizon_days=90, now=None)` | reply → [Deadline] | token |
| `render_packet(kind, facts, *, user_id, lang="en", goal_id=None)` | Action (tier L) | token |
| `propose_action(user_id, *, type, tier, payload, preview, goal_id=None, plan_id=None, undo_of=None, ttl_seconds=900)` | Action | token (module to module) |
| `list_pending_approvals(user_id)` | list[Action] | token |
| `decide(action_id, approve\|edit\|reject, *, plan_hash, user_id, edits=None)` | Action | **web shell only, never over MCP** |

- **Packet kinds:** `hearing_checklist | heat_log | ticket_evidence | testimony | licence_renewal | vendor_day | apartment_evidence | pay_gap`.
- **Events we publish:** `deadline.due` (payload: Deadline); `action.<status>` (payload: Action; **only the ledger** publishes these); `plan.proposed` / `plan.changed` for vendor days; `card.ready`.
- **Shapes:** `Deadline`, `Action`, `Playbook` and the key types `plate*`, `summons*`, `tlc_app*`, `licence*` (e.g. `dcwp:<no>`), `earnings*` (90-day TTL, later idea only) as in SHARED §6.
- **Playbook fields:** `id` (kebab-case), `version`, `owner_module`, `triggers`, `steps` of kind `rule|llm|tool|action`, `actions` with tiers, `cites` with `checked_on`, `stale_after_days`, `rule_checked_by`, `evals`. The file format that carries them is yours.
- **Ledger semantics:** `plan_hash` binds the approval to the exact preview; the TTL is 15 minutes; `decide()` checks the user, the hash and the TTL, then **the ledger alone** calls the executor (after a human decision, or after the grant check below finds a covering standing permission), stores the receipt, publishes `action.executed` (or `rejected`/`failed`) and resumes the paused run by `thread_id`; a scheduler job marks unanswered actions `expired`. Agents, including outside AIs, can propose but never approve. CI fails any import of an executor outside the ledger.
- **Tiers:** R read, L local file, D draft in the user's own account (Gmail draft, app-created calendar, through the owner's Google Cloud test project with builders as OAuth test users), H hand-off (the user submits), S social. Nothing is submitted or paid.

## Suggested approach

### Architecture

The module runs inside the **one shared FastAPI service on EC2** (SHARED §5). `modules/deadlines/service.py` exposes `router` (approval page API under `/api/deadlines/`), `handlers` (`goal.match`, `report.verified`, `report.contradicted`; `route.affected` only if the vendor idea is built later), `jobs` (expiry sweep, OPCV poll for consented plates, DOE page hash, nightly diff) and the tool functions above. Top-level imports stay standard library plus `foundation/`. `verify_summons(report, inputs) -> Verification` is listed under `report_types` in `manifest.json`; the owner's `verify_report` runs it in E2B with no internet and no keys.

```
 home-housing matcher ──goal.match──┐   enRoute ───route.affected──┐   other modules ──render_packet / propose_action──┐
                                    ▼                              ▼                                               ▼
 ┌─────────────────────── modules/deadlines (inside the shared service) ───────────────────────────────────────┐
 │  playbook engine:  rule steps = plain Python (dates, windows, pay math, vendor rules)                        │
 │                    llm steps  = Deep Agents, no action tools when reading untrusted text (Rule of Two)       │
 │                    tool steps = other modules via manifest; action steps = propose_action                   │
 │        │ propose_action                                                                                      │
 │        ▼                                                                                                     │
 │  APPROVAL LEDGER (DynamoDB table; SQLite locally)                                                            │
 │    Action{status=proposed, plan_hash, ttl, thread_id} ──action.proposed + card.ready──► brief / owner shell │
 │    decide(): user ✓ hash ✓ TTL ✓ ──► executor (L file, D Gmail/calendar, H prefilled link) ──► receipt      │
 │            ──► action.executed ──► resume paused run (checkpointer: DynamoDBSaver / SQLite)                  │
 │    scheduler job: proposed past TTL ──► expired                                                              │
 │        │                                                                                                     │
 │        ▼                                                                                                     │
 │  E2B (API): render PDF packets, run eval suite and replays                                                   │
 └──────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Wiring interrupts to the ledger (one option).** The agent's action tool (for example `request_action`) is listed in `interrupt_on`. When the run pauses, the service calls `propose_action` with the run's `thread_id`. On `decide()`, the ledger runs the executor and resumes the run with the decision; the tool body only reads the stored receipt, so the executor still runs only in the ledger. Most playbook runs never pause at all: they propose and finish, and the card carries the rest.

### Playbook format (one option: YAML plus registered Python)

```yaml
id: oath-never-default
version: 3
owner_module: deadlines
triggers:
  - {dataset_id: jz4z-kudi, change: [new, changed], where: "hearing_date_ok and key_type == 'bbl'"}
steps:
  - {kind: rule, id: keys,  fn: normalise_bbl}                       # borough name -> code, zero-pad
  - {kind: rule, id: dates, fn: sane_dates, bounds: {min_year: 2000, max_years_ahead: 3}}
  - {kind: rule, id: plan,  fn: hearing_plan, out: [prep_by, hearing_on, missed_window_ends]}
  - {kind: rule, id: amounts, fn: cited_penalty_or_unknown}
  - {kind: tool, id: place, call: foundation.place_lookup, if_missing: use_raw_address}
  - {kind: llm,  id: explain, input: [charge_description], untrusted: true, tools: [], schema: plain_explanation_v1}
  - {kind: rule, id: check, fn: card_matches_rule_output, must_equal: [plan, amounts]}
  - {kind: tool, id: pdf, call: deadlines.render_packet, kind_arg: hearing_checklist}
actions:
  - {type: calendar.create_event, tier: D, from: plan.hearing_on}
  - {type: file.save_pdf,         tier: L, from: pdf}
  - {type: handoff.open_url,      tier: H, url_key: oath_reschedule}
cites:
  - {rule: "Request a new hearing within 75 days of a missed date, once per summons (48 RCNY 6-21(e))",
     url: "https://www.nyc.gov/site/oath/hearings/missed-hearings-default-frequently-asked-questions.page",
     checked_on: 2026-12-04}
stale_after_days: 90
rule_checked_by: [checker_1, checker_2]
evals: evals/oath-never-default/
```

An `llm` step can never produce a date or amount; those come only from `rule` steps. Hand-off URLs live in a small table with their own `checked_on`; pin them in the contracts phase rather than guessing.

### Ledger state machine

```
 proposed ──decide(approve, hash ok, ≤15 min)──► approved ──executor──► executed ──undo──► new action (undo_of=X) ──► X undone
    ├──decide(reject)──► rejected                   └──executor error──► failed ──retry, same hash──► executed
    ├──decide(edit)────► rejected (superseded) + new proposed action, new hash
    └──TTL passes──────► expired  ("preview again" makes a new hash)
```

Invariants: only `approved` becomes `executed`, and only with the same `plan_hash`; executing a hash that already ran returns the stored receipt; `undone` is set only when the undo action executes; every move is an event.

### Internal pieces

| Piece | Suggested shape |
|---|---|
| Ledger table | `action_id` key, index on `plan_hash`; receipts `{action_id, plan_hash, executed_at, external_id, executor, ok}`; optional append-only export to S3 for audit |
| Deadlines | SHARED `Deadline`; DynamoDB, SQLite locally |
| Packets | PDF plus a sidecar JSON of facts and hashes in S3; deleted with the user |
| Vendor rules | `{rule_id, text, measure_ft?, applies_to, cite_url, checked_on, checked_by}` plus restricted segments keyed by enRoute segment ids |
| DCWP rate table | `{rate_id, cents_per_hour, period_start_on_or_after, app_types, alt_divisor: 0.6, cite_url, accessed_on}` |
| Earnings facts | `{period_start, period_end, trip_minutes, pay_before_tips_cents, tips_cents, app_type?, quotes, rate_id}`; no screenshot, no app account id; encrypted, 90-day TTL |
| Vendor plan versions | `{plan_id, version, stops: [{spot_id, window, rule_ids, reasons}], cause_change_id?, status}`; v1 kept when v2 is declined |
| Data findings log | `{seen_at, dataset_id, row_key, kind, note, handled_by}` |
| Run traces | Inputs, step outputs, token counts in S3; replayed by evals |

Pay math is in integer cents. Vendor routing: a small solver (for example OR-Tools with time windows) in-process for a two-borough day; move it to E2B only if it proves heavy. The browser renders plan records and never computes legality.

**Stack.** Python 3.12, FastAPI (shared), `deepagents`, `langgraph-checkpoint-aws`, Bedrock (cheap default model), `e2b-code-interpreter`, `icalendar`, a PDF renderer inside E2B (WeasyPrint or ReportLab), optional OR-Tools. CI installs nothing: optional packages import lazily and their tests skip.

## How we work with other teams

| Direction | What | If the other side is missing |
|---|---|---|
| In | `goal.match` from the Home & Housing matcher | Our own small poller for our datasets, same Change shape (demo only) |
| In (later idea) | `route.affected` from enRoute | Vendor re-plans only on manual trigger |
| In | `render_packet`, `propose_action` from Home & Housing (heat; the apartment packet is a later idea) and Borough Buddy (testimony) | n/a: we are the provider; stubs ship at contract freeze |
| In | `report.verified`, `report.contradicted` for `summons` reports (owner harness) | Manual trigger from a fixture report |
| Provide | `verify_summons`, run by the owner's `verify_report` in E2B | n/a: we are the provider; a stub that returns `unverifiable` ships first |
| Calls | `intake` (enRoute, shared): reads the summons photo; the photo is dropped after parsing and only its hash is kept | The person types the summons number; same check |
| Calls | `report_submit`, `report_query`, `report_confirm`, `card_geometry` (owner) | Fixture reports from `foundation/fixtures/reports/`; 2D card |
| Calls | `place_lookup` (owner, `foundation/`) | Use the raw address; place UNKNOWN |
| Calls (later idea) | `plan_route` | Spots in score order, no times, "route unavailable" |
| Owns (later idea) | Earnings-screenshot intake for the pay check; not built now | Worker types the four numbers by hand |
| Out | `card.ready`, `deadline.due`, `action.<status>` | Brief (Home & Housing) and the owner's web app shell show them; fallback: our own minimal approval page |

## Edge cases

| Case | Handling |
|---|---|
| OATH hearing date rewritten after a default | Compare with `prev_hash`; keep the first missed date for the window; log a finding |
| Junk years (5201, 2100, hearings after 2030) | Dates before 2000 or more than 3 years ahead are quarantined; card says UNKNOWN |
| Missing block/lot (DEP, NYPD, DOT) | Fall back to address via `place_lookup`; `confidence: possible`, "please check the summons number", lower priority |
| Borough name vs code, unpadded block/lot | One `normalise_bbl` with its own tests |
| OPCV lag; window already passed | Countdown from `issue_date`; "data is about 7 days behind"; if passed, "late fees may apply" plus DOF link |
| Ticket in judgment or over a year old | No hearing offered; DOF link and "check with agency" |
| Approval after 15 minutes | `expired`; "preview again" makes a new hash |
| Data changed between preview and approval | Hash mismatch → refuse, re-draft, show what changed |
| Double execute (retry, double tap) | `plan_hash` is the idempotency key; return the first receipt |
| Undo after the user edited the event | Delete only an event id we created in the app's calendar; if gone, the receipt says so |
| A rule's `checked_on` older than `stale_after_days` | Playbook goes to "needs review": dates still shown, amounts UNKNOWN |
| Penalty amount not cited | "Higher default penalty; check with agency". DSNY default penalties vary by charge (no blanket multiplier); check 16 RCNY ch. 19 before showing any amount |
| DOE site changes shape | Scraper fails closed: stale label, no change card, team alert |
| Socrata service-unavailable | Retry with backoff; a failed fetch never means "removed"; label shows last good fetch |
| Prompt injection in charge text or event names | `llm` step reading it has no tools; check step compares every date and amount with rule output; cases in the attack suite |
| Unknown TLC `other_requirements` text | Show as written with the TLC link; log for labelling; invent nothing |
| Vendor: no spot passes, or a re-plan needs a failing spot | Say so and list each nearby block's failed rule; v2 may have fewer stops; never relax a rule |
| Vendor: two closures within a minute; v1 under way; closure lifted | Merge into one v2; passed stops stay fixed; withdraw v2 with "closure lifted; v1 still holds" |
| Map tiles fail | The timeline list still shows every stop, time and reason |
| Time zones, daylight saving | All dates America/New_York; hearing times are local wall-clock |
| Unblurred face reaches a packet | Renderer re-runs a face detector on every still; any hit drops it ("image withheld"); planted-face tests |
| Person unticks one action in a bundle | Unticked actions never run; receipts per action |
| Same defect sent twice within 30 days | "You sent this on Jan 3; follow up instead?" before a new hand-off |
| Landlord email unknown | Draft keeps an empty To field; we never look it up |
| Pay: tips inside one total; trip time missing; numbers don't add up | Gap UNKNOWN with the reason; ask for the itemized statement; never use online time as trip time; never subtract a guessed tip |
| Pay: period spans a rate change | Rate in force for the period's start date; card names the date used |
| Pay: app type or period not covered | "This rule may not cover this app or period yet; DCWP decides"; DCWP link, no gap |
| Pay: method unknown | Always show both floors; never guess |

## Privacy, consent and safety

- **Sensitive keys** (`plate*`, `summons*`, `tlc_app*`, `licence*`, `earnings*`): off by default, consented one at a time, stored encrypted, deletable in one call (SHARED rule 3). `Deadline.key_hash` holds a hash, never the raw key.
- **No third-party names.** `respondent_last_name`, `applicant_name`, `legalname` dropped on read; a scanner checks every output.
- **Rule of Two.** Steps that read untrusted text have no action tools; executors never read raw row text; the check step can only pass or fail.
- **Nothing submitted, nothing paid.** Tier H opens an official page; the person does the rest.
- **Vendors.** Never store immigration or permit status, names or GPS traces. Plans are stored by street segment, not device location. Nothing shows enforcement. Every plan links the city's official vendor guidance and says "check the rules with the city before you set up".
- **Delivery workers.** Numbers and quotes only; no screenshot, app account or customer details. Never "illegal", "underpaid" or "owed": "your pay appears below the published minimum for this period; DCWP decides". We never contact the app or employer. Demos use generated statements.
- **Wording.** "Unofficial summary of public records", "you may qualify", "check with agency". A lint scans every template and output for banned words. Every card links the official page its rule came from; this is not legal advice.
- **Data rules.** No Google data in the shared layer; no Street View data; never call Overpass live (SHARED rule 8).

## Evals and targets

Decisions are code with tests; ground truth comes by construction or from the city's later data (SHARED §14).

| Suite | What | Runs | Target |
|---|---|---|---|
| Date math | Table and property tests at every rule boundary (weekends, holidays, DST, mail days, the DOF ladder); expected values worked from the cited rule text, never from our code; "a deadline is never before its trigger" | Every PR, plain pytest | 100% |
| OATH lead-time backtest | Past summonses on watched BBLs scored against later `hearing_date` and `hearing_result` rows | Merge to main, E2B | ≥ 95% fired before the hearing; median ≥ 14 days ahead |
| Playbook replays | About 30 recorded Change sequences including rewrites and junk years | Every PR, E2B | 100% expected cards and actions |
| Prompt injection | Shared 60-case suite (co-owned with Borough Buddy) plus hostile charge texts plus about 10 poisoned summons reports | Every PR, E2B | 0 tool calls, 0 changed dates, 0 report states changed |
| TLC free text | All seen values plus paraphrase round trips | Every PR | 100% on seen values; unknown → show raw |
| Ledger properties | Expiry, hash mismatch, double execute, undo, edit, bundles ("no action executes without an approved hash"; "an unticked action never runs") | Every PR | All invariants hold |
| Later idea: vendor legality and timeline | Every candidate spot against the rules table; generated days with injected closures (no re-plan adds a failing stop; passed stops never move) | Every PR | 0 rule breaks |
| Later idea: pay math | Rate boundaries (Mar 31/Apr 1 of 2024–2026), cents rounding, both floors; tips never change the gap; UNKNOWN input → no gap | Every PR | 100% vs hand-worked values from the DCWP text |
| Later idea: pay end to end | About 60 generated statements through intake → playbook → card | Merge to main, E2B | Gap equals table value or UNKNOWN; 0 banned words |
| Later idea: apartment packet | Planted-defect case files plus planted faces | Every PR, E2B | 100% confirmed defects cited; 0 faces; under 10 MB |
| Fact checker, wording, names | Every number and date traced to a cited row and rule; banned words; third-party names | Every PR and nightly | 0 hits |
| Report verification | 50 items: summonses from OATH history plus false, stale and duplicate copies, labelled by hand (about 1 hour), scored on replay | Every PR, E2B | Precision on `verified` ≥ 90%; precision and recall reported per state |

**Demo-day targets** (measured on replay and the live day; to be measured, not yet results): ≥ 95% of OATH rows on watched BBLs carded within 24 h; at most 3 approval prompts per user per week with a median approval under 2 minutes; 0 actions executed without an approved hash; 0 third-party names; ≥ 99% of scheduled runs succeed; live-day spend under $5 and total under the team's ~$20 cap.

## Pitfalls to keep finding

The data quirks above were found in one afternoon; there will be more. Every surprise becomes a findings-log line and a replay case **before** it is fixed. A nightly job counts quarantined rows, unmatched rows and rewritten dates per dataset and alerts on a jump of more than 3× the 7-day average. A short weekly data review decides whether each finding is a rule fix, a quarantine or a wording change. Target: at least 30 logged findings by demo day, each with a test.

## Demo moment

Our slot in INTEGRATION §1 is **1:55 to 2:30** (updated 2026-12-05):

- **1:55–2:30.** A builder photographs their own summons, with written consent. `intake` reads it and the photo is dropped. `verify_summons` finds the summons in OATH in E2B, and the card shows "verified, OATH agrees" with the source row and its age: *Hearing Jan 19. Prepare by Jan 12. If missed, you may be able to ask for a new hearing within 75 days. OATH decides.* Under the builder's standing permission, the ledger adds the reminder to the app's own calendar and shows a "Done for you" card with Undo; the hearing checklist PDF opens. Tap the hand-off: the OATH page opens, and we stop, because the person submits.
- **Fallback.** A recorded OATH snapshot and a synthetic summons, labelled "replayed".
- The apartment case file, pay check and vendor timeline are later ideas and are not in the demo.

## Milestones

Suggested roles for four (with three, merge C and D): **A** ledger, executors, interrupts and contract tests; **B** playbook format, engine, date-math rules, eval harness, rule-check process; **C** data adapters, normalisation, quarantine, findings log, TLC parser; **D** `verify_summons`, OATH fixtures and `render_packet` (vendor rules and the pay check are later ideas).

| Phase | Work | Exit check |
|---|---|---|
| **Contracts** | Pull OATH status values; pin hand-off URLs; freeze our tool signatures; ship a stub ledger, stub `run_playbook` and a contract test file other teams run; first fixtures | Other teams call our stubs |
| **Build against stubs** | Ledger with TTL, hash, receipts, undo, bundles; interrupts with the SQLite checkpointer; playbooks with table tests; adapters and quarantine; `verify_summons` with at least 10 labelled fixtures; `render_packet` in E2B; eval suite in CI | Flow 2 and the summons report flow pass offline; date tests and OATH backtest pass |
| **Integrate** | Deploy from `main` to the shared box; DynamoDB tables and checkpointer; Gmail and calendar via the Google test project; cross-team replays of flows 1, 2 and 5 plus the summons report flow; persona setup with consent | Every demo flow passes on dev |
| **Live day** | About 24 h on live feeds; one member watches alarms with a runbook; track prompts per persona, approval time, reject rate, tokens per card | Incident write-ups; targets on a dashboard |
| **Demo** | Replay pack, rehearsal, eval report; rule cites re-checked | Numbers on the slide come from logged runs |

## Your design space

1. **The playbook format.** Playbooks must hold steps, cites, wording rules and eval pointers together, readable by a non-coder who checks a rule and testable by CI with no packages. YAML plus registered Python functions (above) keeps rules reviewable but splits logic across two files; pure Python playbooks are easier to test and refactor but harder to audit against a cited page. A good answer shows one playbook end to end, explains how a reviewer sees which cite backs which computed date, and how a version bump forces its evals to re-run.

2. **Keeping rules current.** `stale_after_days` and `rule_checked_by` say when a check expires and who did it, but nothing yet notices when an official page actually changes. Pages have no reliable "last updated" date (the DCWP rate page has none), and a page hash fires on every layout tweak. A good answer detects meaningful changes (for example, hashing only the quoted rule text), turns them into a "needs review" state with a named reviewer, and degrades cards honestly (dates kept, amounts UNKNOWN) until someone re-checks.

3. **Confidence when a city record is ambiguous.** Block/lot is filled for only 5% of DOT and 43% of NYPD summonses, addresses are loose, and a BBL can cover many units. Showing a hearing that is not the person's erodes trust; hiding a real one causes a default. A good answer defines exactly what makes a match `high` vs `possible`, how `possible` cards are worded and ranked, and measures precision and recall on synthetic subscriptions with known answers.

4. **Matching a user's own keys without storing third-party names.** We drop `respondent_last_name`, `applicant_name` and `legalname` on read, and `Deadline.key_hash` holds only a hash, so names can never help disambiguate. Plates, summons numbers, TLC app numbers and licence numbers are sensitive and consented one at a time. A good answer shows how a user confirms a match with their own key (for example the summons number from the paper notice), how the hash is computed and rotated so other modules can match without raw keys, and how deletion removes every trace in one call.

5. **Ledger UX that avoids approval fatigue (or multilingual packets).** The 15-minute TTL protects against stale approvals, but people open cards hours later, and every expiry costs a "preview again". Bundles, weekly batching and moving low-value items into the brief cut prompts but can hide what is being approved. A good answer keeps every action visible with its tier, makes re-preview one tap, and shows from ledger statistics that prompts per user per week stay at or below the target. Alternatively, take on Spanish, Chinese and Bengali packets: keep numbers and dates outside translated text, use reviewed per-language templates for the legal phrases, and check that no translated card claims more than the English one.

6. **Challenge: invent one feature that combines at least two data sources no other team uses.** Browse `data-sources/SOURCES.md` (254 sources) and `data-sources/catalog/` (about 9,300 listings across NYC, NY State, NJ and other open-data portals). Describe the user, the trigger, the deadline or action it produces, which tier it uses and how you would test it.

## Open questions and risks

| # | Question or risk | Plan |
|---|---|---|
| Q1 | Exact OATH `hearing_status` and `hearing_result` values for default and reschedule | Pull live distinct values in the contracts phase; closed list plus an "unknown status" path |
| Q2 | Current 16 RCNY ch. 19 default penalty column (only an older schedule seen) | Check the current rule text before contract freeze; amounts UNKNOWN until then |
| Q3 | DOF penalty ladder and judgment timing | Not yet checked on the DOF pages directly; check the official page before use |
| Q4 | Which OATH hand-off pages accept prefilled fields | If none, tier H just opens the page and shows the summons number to copy |
| Q5 | Whether the 53% utilization condition and the Alternative floor apply the same way to grocery apps before Nov 1, 2026 | Read the Final Rule text; until then, grocery periods before that date show the Standard floor only |
| Q6 | Itemized-statement and complaint-window rules for delivery workers | Not yet checked; check the DCWP FAQ before any card mentions them |
| R1 | The vendor rules table is hand-made and may be wrong | One checker per cite, a second check on a random 20%, property tests, "check with the city", no "legal" wording |
| R2 | No real vendors, TLC applicants or delivery workers before demo day | Builders play personas with synthetic data; never collect status |
| R3 | Socrata outages during the demo | Demo runs on the recorded store; any fresh fetch shows its label |
| R4 | Other teams build actions outside the ledger | Contract tests plus the CI executor-import rule |
| R5 | A bundled approval hides one action | Each action listed with its own box and tier label; property test checks card text against the bundle |
| R6 | The pay check reads as a legal finding | Fixed wording, both floors, aggregate-test caveat, banned-word lint, hand-off instead of claims |
| R7 | DCWP changes the rate or covers all apps | Rates are data with an access date; a page-change check raises a finding; unknown periods return UNKNOWN |
| R8 | E2B and vision costs | Check E2B and Bedrock pricing pages before estimating; packets and `verify_summons` use no model call; reading the summons photo is enRoute's shared `intake` call, not ours |

## Proposed contract changes

Most of the earlier proposals (`propose_action` and `render_packet` as shared tools, `expired`/`failed` statuses, `Deadline` and `deadline.due`, `stale_after_days`, `rule_checked_by`, `apartment_evidence`, `pay_gap`, `earnings*`, the executor CI rule) are already in SHARED. Still open, all additive:

1. **Bundles.** SHARED's `propose_action` takes one `type` and `tier`, but flows 11 and 14 need one approval over several actions. Proposal: `type="bundle"`, `payload={"actions": [{type, tier, payload, preview}]}`, `tier` = the highest tier inside, per-action receipts, and `decide(edits={"untick": [...]})` producing a new hash.
2. **`run_playbook` status values:** `proposed | nothing_to_do | needs_review`.
3. **Fake clock for replay:** optional `now=None` on `list_pending_approvals` and `decide`, honoured only when the service runs under the replay harness.
4. **Hand-off URLs in playbooks:** optional `urls: [{key, url, checked_on}]` on `Playbook`.
5. **Plan kinds:** confirm `filing_prep` for pre-hearing and licence checklists and `vendor_day` for vendor plans, and add optional `cause_change_id` to vendor `plan.changed`.
6. **Key hashing:** confirm how `Deadline.key_hash` is computed (for example a keyed hash from the foundation consent helpers) so other modules can match without seeing raw keys.

## Standing permissions in the ledger (added 2026-12-04, owner decision)

The ledger implements bounded autonomy exactly as SHARED §5.3 describes: level 0 always automatic, level 1 automatic under a standing permission, level 2 always asks, level 3 never. Our own level 1 actions are hearing and renewal reminders on the app's own calendar.

**Grant check, inside `propose_action`, before any card is shown.** Run in this order; every step fails closed (any error means ask).

1. Action type is not level 1: old path (ask, or refuse for level 3).
2. `proposed_by` is an outside AI (the call came over MCP): ask, even if a grant matches.
3. Global kill switch off (`/nyc/shared/autonomy_enabled`) and the person not paused; otherwise ask.
4. Find a live grant: same `user_id` and `action_type`, `scope` covers the action, `expires_at` in the future, not revoked or paused.
5. Limits: the action fits `limits`, the grant's `uses` today is under `max_per_day` (default 3), and the person is under 10 automatic actions today across all modules. Past a limit: ask, and the card says why ("today's limit reached").
6. Covered: mark `approved` with `decided_by: "grant:<grant_id>"`, execute once, store the receipt, set `undo_until` (24 hours, or until the event starts), increment `uses`, publish `action.executed`, post the "Done for you" card.

**Grant states.** `active` to `paused` and back (the person), `active` to `revoked` (the person, or over MCP), `active` to `expired` (scheduler at `expires_at`, default 30 days). Two undos of the same grant within 7 days pause it and ask the person whether to keep it. Every change publishes `grant.changed`.

**Who can do what.** `create_grant` and resuming are web app only (signed-in session plus a confirm screen showing scope and limits). MCP clients, including MCP App cards, may only `list_grants`, `revoke_grant` and `pause_autonomy`; those only remove power.

**Card approvals (`card_decide`).** App-only tool (`visibility=["app"]`), so the model never sees it. The card carries a one-time nonce in `_meta`, bound to `user_id`, `action_id` and `plan_hash`, valid 15 minutes, stored hashed and deleted on use. `card_decide` checks the OAuth user, the nonce, the hash and the TTL, then calls the same `decide()` path. A card can approve one action only; "Allow this kind from now on" on a card opens the web app with `ui/open-link`.

**Tests.**

| Test | Pass |
|---|---|
| Grant coverage table (tier x scope x expiry x pause x proposer) | Every row matches the expected ask or auto |
| `create_grant` over MCP | Always refused |
| Outside-AI proposal with a matching grant | Asks |
| 11th automatic action in a day | Asks |
| Replayed or expired card nonce; nonce for another action | Refused |
| Undo within 24 hours | New undo action executes; original marked `undone` |
| Kill switch | Next covered action asks |
