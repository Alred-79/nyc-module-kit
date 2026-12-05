# Home & Housing: details appendix

> This is the long version of [first-arrival.md](../first-arrival.md), the readable spec the team submits as `specs/first-arrival.md`. Read that first. If the two ever disagree, the main spec wins.
>
> **Thesis update 2026-12-05 (overrides everything below).** The main spec now follows "check a claim" ([THESIS.md](../THESIS.md)). Must ship: `verify_no_heat`, the pooled heat case with the `heat_by_floor` layer, the recorder and matcher, the daily brief with the fact checker, and `building_record`. Thermometer photos and voice notes are read by enRoute's shared `intake`; photos are dropped after parsing and only a hash is kept. The reports store is the owner's. Video intake, the apartment case file, lottery alerts and the first-month checklist are later ideas. Our demo slot is 1:15 to 1:55. Sections marked "later idea" below are kept for reference only.
>
> **Ownership moves applied 2026-12-04 (owner decisions).** (1) Home & Housing would own **video intake** (a later idea since 2026-12-05) for the apartment video case file, which was enRoute's: faces are blurred on the phone (raw video never leaves it), a fresh E2B sandbox double-checks the blurred stills, and a cheap vision model on Bedrock labels possible defects. Photo and voice `intake` and `plan_route` stay with enRoute; since 2026-12-05 `intake` is shared, and we read thermometer photos and voice notes through it, not with our own vision call. (2) The owner now provides the **address lookup and place graph** (`place_lookup`, in `foundation/`), the **web app shell** and the **MCP server**, which were enRoute's and Borough Buddy's. Teams plug their screens and tools into them. Everything else is as planned.

Module: home-housing

Branch: `first-arrival` · Team: Home & Housing (3–4 people)

FIXED items come from SHARED.md; everything else is a suggested approach your team may change.

> **Focus update (2026-12-05, replaces the 2026-12-04 focus). Overrides the feature lists below.** Check a claim: tenants' heat reports are checked in E2B against the heat law, outdoor temperature and HPD records, and pile up, as counts only, into one sourced case on the owner's 3D building card.
>
> - **Signatures:** **`verify_no_heat` (a checked case, not a complaint).** The owner's harness runs our check in E2B; each report becomes `verified`, `contradicted` or `unverifiable`, with sources and a replay score. **City memory.** The recorder knows what changed at a building since yesterday and whether that is unusual for it.
> - **Must ship:** (1) `verify_no_heat`: heat-law hours, outdoor temperature (KNYC) and HPD complaints and violations by building; (2) the pooled heat case through the `heat_by_floor` layer: counts only, opt-in through Borough Buddy building groups, withdraw any time; (3) the recorder (taken over from the owner) and the matcher; (4) the daily brief with the fact checker; (5) the lease record (`building_record`). The reports store belongs to the owner.
> - **Later ideas:** 3D lease card extras; owner portfolio (company names and addresses only); apartment video case file with `video_intake` (its privacy design stays below); housing lottery alerts; first-month checklist for new arrivals (the original idea, which gave the branch its name).
> - Full reasoning: [FOCUS.md](../FOCUS.md). The platform, the "Claude can't do this" standard and the standout use cases: [PLATFORM.md](../PLATFORM.md).

## What we are building

A home agent for New Yorkers. It watches the public records about the building you live in or own and tells you when something changes. When something goes wrong, it helps you build a case and drafts the next step. It never acts until you approve.

What users see:

1. **Heat Season Case File.** You log the indoor temperature; we fetch the outdoor temperature ourselves and check every hour against the city's heat rules. When the heat keeps failing, the agent prepares a landlord letter draft, a 311 hand-off and a printable evidence packet. You approve each step.
2. **Building watch.** Alerts on HPD complaints and violations, DOB violations and complaints, after-hours work permits, vacate orders and nearby 311 reports for your building and the ones next to it.
3. **Later idea: Apartment video case file.** You film your own apartment; confirmed defects become a cited case file with possible HPD classes ("HPD decides").
4. **Later idea: Lottery alerts.** New affordable-housing lotteries that are actually open. The agent only ever says "you may qualify" and never applies for you.
5. **Later idea: New-arrival first month.** A short checklist (IDNYC, SNAP centres, libraries, free Wi-Fi, community organizations), a buddy match through Borough Buddy and a commute through enRoute.
6. **Daily brief.** One short message a day, ranked by what matters to you, every number checked against its source row.

We also own three **shared pieces** the other teams depend on (SHARED §2):

- **Recorder (city memory).** Pulls city datasets on a schedule and records what is new, changed or removed.
- **Matcher.** Decides which subscriptions each change hits.
- **Daily brief.** Every module's `card.ready` goes through it.

If the recorder is down, the whole project goes quiet. This team is an infrastructure team as much as a product team.

## Sponsor tools

| Sponsor | What we use it for (Suggested) |
|---|---|
| **LangChain Deep Agents** | The brief writer, the heat and video `case_builder`, the lottery email reader and the arrival helper. `interrupt_on` pauses a run before any tier D, H or S tool; the checkpointer (`DynamoDBSaver` in the cloud, SQLite locally) lets a heat case wait days for an approval. Deterministic logic (diffing, matching, heat-law boundaries, defect-to-class lookup) is plain code with tests, never an agent |
| **E2B** | Runs in E2B's cloud, called by API. (1) Backfills: when a user first adds an address, a sandbox pulls up to 2 years of HPD and DOB history for that BIN so the building view is not empty. (2) Agent-written analysis, for example the HPD complaint-to-violation backtest. (3) LLM-judge eval runs. (4) Second face check on already-blurred stills (template `nyc-media`). Every sandbox: fresh, internet off, no keys, destroyed after, logged. Deadlines renders our PDF packets in E2B through `render_packet` |
| **AWS** | Bedrock for every model call (cheap model by default, our own tagged inference profile), DynamoDB for subscriptions, goals and heat logs, S3 for Change rows and changed snapshots, SES for the brief email, all inside the one shared service on EC2 (SHARED §5) |

## Data sources

All sources are public and need no login. Socrata sources use the shared app token (SODA3 returned 403 without one when checked on 2026-12-04; keyless SODA2 is the fallback). "Checked" means fetched on 2026-12-04 unless noted. The first block is on the owner's recorder list (SHARED §12); the rest are on the second list or are ours to add.

| Source | ID / URL | Checked 2026-12-04 | Cadence (Suggested) | Notes |
|---|---|---|---|---|
| HPD complaints and problems | `ygpa-z7cr` | updated 12-04; newest `received_date` 12-04 | 6 h, 45-day window | Has `bin`/`bbl`. Drop `apartment` (can identify the complainer). 11,043 HEAT/HOT WATER problems received 11-27 to 12-04 |
| HPD violations | `wvxf-dwi5` | newest `inspectiondate` 12-03 | 6 h, 60-day window | `class` A/B/C, `rentimpairing`; drop `apartment` |
| DOB violations | `3h2n-5cm9` | newest `issue_date` 20261203 | daily | Dates stored as text `YYYYMMDD` |
| OATH hearings | `jz4z-kudi` | updated 12-04 | daily | Borough is a name; block 5 digits, lot 4; junk dates exist; summonses appear 1–2 weeks late; drop `respondent_*` |
| Street closures | `i6b5-j7bu` | updated 11-30 | daily | Block level |
| Permitted events / Parks events | `tvpp-9vvx` / `w3wp-dpdi` | updated 12-04 | daily | Brief and new arrivals; the city does not keep past permitted-event rows |
| SLA pending licences | `f8i8-k2gm` (data.ny.gov) | updated 12-04 | daily | Statewide; keep the 5 NYC counties; drop `legalname` |
| MTA elevators, alerts | ENE JSON, subway alerts JSON | 220 outages now, 190 upcoming; 185 alerts | 5 min | Shared with enRoute; alerts churned 17% in 40 min, so diff field by field |
| Notify NYC | Everbridge RSS | 13 items | 15 min | Emergencies |
| Outdoor temperature | NWS `api.weather.gov/stations/KNYC/observations`; Open-Meteo hourly as fallback | KNYC reading 12-04 19:51Z | hourly | NWS needs a User-Agent; fallback is labelled |
| After-hours variance permits | `g76y-dcqj` | updated 12-04 | 6 h | Night and weekend work next door |
| Vacate orders | `tb8q-a3ar` | updated 12-03 | daily | Highest stakes |
| 311 service requests | `erm2-nwe9` | 23.4M rows; re-stamped 63,915 of 74,304 recent rows on 12-03 | hourly, 3-day window | Never trust `:updated_at` |
| Housing Connect lotteries | `vy5i-a666` (+ `nibs-na6y`) | updated 11-02 (monthly); 47 "Active", 846 "Tenant Selection", 55 "Closed", 841 "All Units Filled" | daily check of update time | "Active" is not "open"; always check `lottery_end_date` |
| DOB complaints | `eabe-havv` | updated 12-04 | daily | Construction next door |
| DOB NOW permits / filings | `rbx6-tga4`, `w9ak-ipjd` | not yet re-checked | daily | Adjacent-lot work |
| Boiler inspections | `52dp-yji6` | not yet re-checked | weekly | Heat context |
| HPD registrations | `tesw-yqqr` | updated 12-01 | weekly | Owner shown as a company only |
| Executed evictions | `6z8x-wfk4` | updated 12-04 | daily | Building-level counts only |
| LL84 energy and water | `5zyy-y8am` | updated 11-18 | monthly | Building view only; 265 columns, allowlist about 8 |
| SNAP centres (+ wait times) | `tc6u-8rnp` (`gqk4-hny9`) | updated 07-01 / 11-16 | weekly | Checklist |
| Wi-Fi hotspots | `yjub-udmw` | last updated 2019 | monthly | Shown "as of 2019" |
| Libraries, community orgs | Facilities DB `ji82-xba5`; Queens Library `kh3d-xhq7` | not yet re-checked | monthly | Checklist |
| IDNYC centres | nyc.gov/idnyc page (HTTP 200). `rtmc-bhid` is statistics, not locations | page up 12-04 | weekly | Checklist; link, do not scrape |
| Admin Code Title 27, ch. 2 (Housing Maintenance Code) | official code text | see defect table | n/a | Code sections cited in the defect table |

**Not used.** NYCHA portal tickets, official rent history (we only prefill the DHCR request), eviction court dates, the Housing Connect private interface, StreetEasy and Zillow, re-rental listing scraping (`data-sources/AVOID.md` and INTEGRATION §6), Google data, Street View data, live Overpass calls, and auto-submitting anything.

---

## Why it matters

Heat and repair disputes are won or lost on evidence: dated readings next to the outdoor temperature, and proof the city already knows. Tenants rarely have it in a usable form. City records about a building change daily, but nobody watches them for the people who live there, and a homeowner can miss an OATH hearing on their own lot until a default. New arrivals face a dozen first-month tasks with no order. JustFix (Building Alerts), Heat Seek and Homey (lottery alerts) cover parts of this; "it already exists" is not a reason to cut. Our version is one agent over every source, each claim links to the exact row, and nothing happens without approval.

## Users

| Persona (fictional) | What they need |
|---|---|
| **Rosa, rent-stabilized tenant** in an old walk-up | Heat evidence an inspector or court will accept; early warning of violations or a vacate order |
| **Dev, tenant organizer** | A building-wide picture from evidence neighbours chose to share, for a meeting or an HP action |
| **Amara, new arrival** (first month) | An ordered checklist: ID, food benefits, Wi-Fi, library card, a person to ask, a working commute |
| **Luis, lottery applicant** | Lotteries that are actually open and that he may qualify for, before the deadline |
| **A small homeowner** (1–4 family) | A DOB violation or OATH hearing on their lot before it defaults; construction next door |
| **Everyone on the brief** | One short, correct message a day that is about them |

## Standout use cases

Each reads trigger → agent → approval → outcome.

1. **Heat Season Case File (flow 1).** At 11 pm Rosa logs 58 °F and a thermostat photo (read by enRoute's shared `intake`). The 10 pm–6 am floor is 62 °F whatever the weather, and this is her third failure in 7 days. → The case builder attaches the KNYC outdoor reading and this week's HPD heat complaints at her BIN, calls Deadlines `render_packet("heat_log")` and drafts a landlord letter. → One `propose_action`: Gmail draft (tier D) plus a pre-filled 311 hand-off (tier H; she submits). → The brief tracks "HPD complaint open, day 2".
2. **Building watch.** HPD issues a Class C violation at a watched BIN. → Recorder `new` Change, matcher hit on `bin`, ranked top stakes. → Read only. → "Class C (immediately hazardous) violation issued 12-03 at your building [row link]"; `explain(card_id)` shows the row.
3. **Construction next door.** An after-hours permit appears for the adjacent lot, Saturday 7 am–5 pm. → Matched through a `boro_block` key added at subscribe time. → Friday-evening alert; if 311 noise reports appear outside those hours, a pre-filled 311 hand-off (H).
4. **Later idea: Apartment video case file (flow 11, demo slot).** Rosa films her own apartment after a consent screen. → Our video intake (moved from enRoute) blurs faces on her phone, a fresh E2B sandbox double-checks the blurred stills, then a cheap Bedrock vision model returns `defects` (label, timestamp, face-blurred still, confidence). The case builder maps each to a possible class from a fixed table, attaches open HPD rows at her BIN and asks her to confirm each ("Is this the leak at 0:42?"). → Deadlines `render_packet("apartment_evidence")`; one approval covers a 311 hand-off (H) and a landlord Gmail draft (D). → Wording is always "may be a Class B condition; HPD decides".
5. **Building X-ray, our half (flow 10).** enRoute's optional Building X-ray card asks `whats_new` for "changed this month". Only if someone taps "watch" there does enRoute post the optional `building.watched` event; we then create a `bin` subscription.
6. **Later idea: Lottery alert.** A new `vy5i-a666` row appears, or Luis pastes his own Housing Connect email. → The reader extracts household size and income bands and compares them with what he entered (consent required), then checks `lottery_end_date`. → Nothing to approve; the agent never applies. → "You may qualify for units at [development]. Deadline [date]. Apply yourself on Housing Connect." Deadlines adds a reminder.
7. **Later idea: New-arrival first month (flow 7).** Amara picks "I just moved here" and gives her neighbourhood, not her address. → A 10-item checklist with the nearest IDNYC centre, SNAP centre (with wait time) and library; Borough Buddy `post_intent(activity="buddy")`; enRoute `plan_route`. → She approves the buddy post (S). → Items done after 30 replayed days are measured.
8. **Organizer pools heat logs.** Six tenants opt in through a Borough Buddy group. → Only counts and times are combined ("6 households, 41 failing hours this week"). → Each tenant approves sharing (S) and can withdraw. → A one-page summary for the tenant meeting.
9. **Homeowner hearing (flow 2).** An OATH case appears for a small homeowner's BBL. → Card with Deadlines' countdown. → The homeowner approves a calendar entry (D).
10. **One brief, not two alerts.** enRoute sends `card.ready` for an elevator outage at a user's station; the brief merges it with ours by `dedupe_key`.

## Features

| Demo day (on the owner's recorded history, replayed) | Stretch |
|---|---|
| Recorder code on the §12 sources plus the second list, with replay | 25+ sources; a public "changes for any BIN" feed |
| Matcher with spatial expansion (BIN → BBL, block, neighbours, CB) | Radius subscriptions; route subscriptions from enRoute |
| Heat Case File: log, photo intake, hourly rule check, letter, 311 hand-off, packet | Bluetooth thermometer upload; HP-action packet |
| Building watch: HPD, DOB, after-hours permits, vacate orders, 311 | LL84/LL97 owner view; liens `9rz4-mjek`; facade inspections `xubg-57si` |
| Apartment video case file (later idea since 2026-12-05; it was the headline demo): phone face blur, E2B second check + Bedrock vision, per-defect confirm and one approval | Second-visit diff ("the leak looks larger than on Jan 3") |
| Later idea: lottery alerts from `vy5i-a666` plus pasted emails | Forwarding by email (needs SES receiving; owner decides) |
| Later idea: new-arrival checklist with Buddy and enRoute hand-offs | Spanish and Chinese briefs (checker runs on the translated text) |
| Daily brief: ranker, fact checker, SES email and the owner's web app shell | RSS, ICS feed of deadlines, web push |
| `whats_new`, `subscribe`, `list_goals`, `explain` exposed through the owner's MCP server | Organizer dashboard per building |
| Organizer pooling (counts only) | Building view for an apartment you are about to rent |

---

## Shared pieces we own (FIXED)

These come from SHARED §6–§8 and §11. Change them only through the owner (rule 10).

| Item | FIXED contract |
|---|---|
| `whats_new(place, since, *, kinds=None, limit=None)` | open; reply → `{changes: [Change], freshness: {source_id: {last_complete_run, status}}, unknown: [source_id]}`. A source we could not read is listed in `unknown`, never reported as "no changes" |
| `subscribe(goal)` | token; returns `list[Subscription]`; raises `ConsentRequired` for a sensitive key without `consent_at` |
| `list_goals()` / `explain(card_id)` | token; return a `reply`. `explain` shows the card, why it is yours, and the exact source rows behind it |
| `city.change` | payload is a Change, one per row event |
| `city.schema_changed` | `{source_id, dataset_id, added, removed}` |
| `source.health` | `{source_id, last_complete_run, status: fresh\|delayed\|down}` |
| `goal.match` | `{change, subscription}`, sent to the module owning the goal; we never read another team's goal params |
| Shapes | Change, Subscription, Goal, Card exactly as in SHARED §6; a home address is always `sensitive: true`, even as a `bin` key |
| Freshness limits | Rule 2: MTA 15 min, closures 8 days, events and Parks 48 h, NWS 6 h, HPD and OATH 2 days; cards past the limit refuse and say so |
| Removal | **A failed fetch never marks rows removed** (SHARED §14) |
| Evidence and wording | Every number in the brief matches a cited row or is blocked; "Unofficial summary of public records"; "you may qualify", never "eligible" |
| Actions | Only through `propose_action`; we never call executors or `decide` |

**Recorder run model (FIXED by SHARED §12).** The owner starts a basic recorder now (a free GitHub Actions schedule) so history exists by demo day; Home & Housing takes it over and extends it inside its module once that exists. Until then the workflow writes Change rows and changed raw snapshots to S3 through an OIDC role. GitHub can delay scheduled runs; gaps are reported through `source.health`, never hidden. History exists only from the day recording starts; a missed day cannot be backfilled for datasets that keep only the current row. For the live day the same code runs as a `jobs` entry inside the one shared FastAPI service on EC2. The module loads through `modules/home-housing/service.py` (SHARED §5.2).

---

## Suggested approach

### Architecture

```
 GitHub Actions schedule (until demo day)        shared service on EC2 (integration, live day)
            │                                       │  jobs: recorder (per-source cadence)
            ▼                                       ▼
        record(source) ── same code ─────────── record(source)
            │  allowlist → row hash → diff → Change rows + changed snapshots → S3
            │  run result → source.health ; field-set change → city.schema_changed
            ▼
   outbox-backed in-process bus: city.change
            │
            ▼
   matcher (handlers["city.change"]) ── key lookup in subscription index (DynamoDB / SQLite)
            │ goal.match
     ┌──────┴──────────────────────────────────────┐
     ▼                                             ▼
 home-housing goals                          other teams' goals
 heat case, video case, watch, lottery       (enRoute, Buddy, Deadlines)
     │ propose_action (deadlines ledger) ◄─ interrupt_on + checkpointer
     │ card.ready ◄──────────────── card.ready from every module
     ▼
 brief job (cron, e.g. 07:00): rank → Deep Agent writes (Bedrock, cheap model;
 template at the token cap) → fact checker blocks unmatched numbers → SES + owner's web shell
```

Locally everything runs with SQLite, a local folder for S3, the in-memory bus, a model stub and fixtures (SHARED §9.5). No Step Functions, Lambda or EventBridge buses or rules; they are not needed.

### `service.py` (Suggested)

| Entry | What |
|---|---|
| `router` | `/api/home-housing/` heat log, checklist, defect confirm screens |
| `handlers` | `city.change` → matcher; `goal.match` → our goals; `card.ready` → brief queue; `building.watched` → `subscribe`; `action.*` → case status |
| `jobs` | recorder per source (live day only), `brief` (daily cron), `heat_check` (hourly), `log_reminder` (22:30 while a case is open) |
| tools | `whats_new`, `subscribe`, `list_goals`, `explain` |

### Recorder internals (Suggested)

- **Source registry**: one JSON file in the module (stdlib only, so CI loads it). Each entry sets cadence, key fields, a column **allowlist**, a denylist with reasons, place-key columns, date formats and bounds, `stale_after`, and `removal_meaning` (`deleted`, `out_of_window` or `full_replace`). Only allowlisted columns are hashed, stored or shown.
- **Diff**: hash the allowlisted content columns, never `:`-prefixed system columns. Keep a count per key (duplicates are a multiset). A changed hash gives `changed` with `changed_fields`; a count change sets `count`.
- **Removal**: only after 2 complete runs in a row without the row, and only where `removal_meaning` says a disappearance means something.
- **Partial runs**: retry 3 times with backoff, then mark the run incomplete; incomplete runs never remove rows; after 2 missed cadences `source.health` goes `delayed`.
- **State layout**: a compact per-source hash index in S3 under our prefix, so the GitHub Actions run and the service read the same state; Change rows appended per source and day; raw snapshots only when a hash changed (30-day lifecycle, SHARED §10).
- **Replay**: `as_of(source_id, ts)` and a replay pack the owner's `foundation/replay.py` can re-emit.

### Matcher (Suggested)

Spatial expansion happens at subscribe time: a home address becomes subscriptions on its BIN, BBL, `boro_block`, up to 6 neighbouring BINs on the same block face, the CB and the NTA. Matching is then a plain key lookup with no geometry, so a Change with 3 place keys costs 3 reads. Index key `key_type#key_value`. Multi-BIN lots: BBL-only rows go out as "on your lot" at lower stakes.

### Brief (Suggested)

- Collect our cards and every module's `card.ready`; merge by `dedupe_key`; drop expired.
- Rank by stakes × proximity × novelty × the person's role; at most 5 items plus "N more".
- A Deep Agent writes the sentences on a cheap Bedrock model; at the module's daily token cap it falls back to templates and says so.
- The fact checker matches every number, date and address to a cited Fact; a line it cannot match falls back to the template line, then is dropped and logged.
- Delivery: SES (sandbox mode, verified builder addresses only) and the owner's web app shell.

### Heat rule (plain code, table-tested)

From HPD's Heat and Hot Water page on nyc.gov and NYC Admin Code §27-2029 (re-check before the demo): season Oct 1–May 31. 6 am–10 pm: indoors at least 68 °F **only when outdoors is below 55 °F**. 10 pm–6 am: at least 62 °F whatever the outdoor temperature. Hot water at least 120 °F all year. Every reading stores the outdoor temperature and where it came from.

### Defect → possible HPD class (plain code, cited)

A fixed table in code; the model only writes the sentence around it. Order numbers are those seen in `wvxf-dwi5`. Every row is re-checked against the official Admin Code before the demo (INTEGRATION §7).

| Video-intake label | Possible class | Code section | HPD order no. in data | Card wording |
|---|---|---|---|---|
| `missing_smoke_detector` | B | §27-2045 | 702 | "may be a Class B condition (§27-2045); HPD decides" |
| `missing_co_detector` | B | §27-2046.1 / .2 | 1502 | "may be a Class B condition (§27-2046.1); HPD decides" |
| `pests` (roaches) | B | §27-2018 | 568 | "may be a Class B condition (§27-2018); HPD decides" |
| `mold` | A, B or C by size and place | §27-2017.3 | 550 | "may be a Class A, B or C condition; HPD decides" |
| `peeling_paint` (non-lead) | A | §27-2013 | 556 | "may be a Class A condition (§27-2013); HPD decides" |
| lead paint | none shown | not yet checked against the official code | n/a | link to HPD's lead page only |
| window guard missing | C | §27-2043.1 | 790 | "may be a Class C condition (§27-2043.1); HPD decides" |
| `leak`, `broken_window` | not yet checked against the official code | not yet checked against the official code | n/a | defect and timestamp only, "HPD decides" |
| `thermostat_reading` | heat rule | §27-2029 | n/a | joins the heat case |

If HPD issues a violation, HPD's published correction windows apply (not yet checked against the official code; state them only as "if HPD issues a violation"). The checker blocks "violation", "illegal" and "must" in any line about an unconfirmed defect.

### Data model (Suggested)

| Store (cloud / local) | Key | Holds |
|---|---|---|
| S3 `<env>/home-housing/changes/` / folder | source, date | Append-only Change rows (replay source) |
| S3 `<env>/home-housing/raw/` / folder | sha256 | Changed raw snapshots |
| S3 `<env>/home-housing/state/` / folder | source | Row hash index, counts, missing-run counters, field-set hash |
| DynamoDB `nyc-<env>-home-housing-subscriptions` / SQLite | `key_type#key_value`, `sub_id` | owner, goal, sensitive, expiry |
| `...-goals` | `user_id`, `goal_id` | Goal (heat, video case, building, lottery, arrival, homeowner) |
| `...-heat-log` | `user_id#case_id`, `reading_ts` | indoor, outdoor, outdoor source, rule, pass/fail/UNKNOWN, photo ref |
| `...-brief-items` | `user_id#date` | Ranked cards, checker result, useful / not feedback |
| Encrypted attributes (owner's consent helpers) | n/a | Exact address, income band, household size |

### Stack

Python 3.12, FastAPI router inside the shared service, Deep Agents with `interrupt_on` and the LangGraph checkpointer, Bedrock (cheap model by default; a stronger one only where an eval shows the cheap one fails), E2B by API, DynamoDB, S3, SES. Tests use stdlib `unittest` and fixtures, because CI has no packages or keys; optional packages are imported inside functions.

---

## Data facts and pitfalls already found

| Pitfall | What we saw (dated) | Suggested handling |
|---|---|---|
| **Re-stamped rows** | 311 re-stamped 63,915 of 74,304 recent rows on 2026-12-03 with no content change | Hash content columns only; a re-stamp gives 0 Changes; log a re-stamp count per run |
| **Source outage** | HPD returned "Service unavailable" once on 2026-12-04 and worked minutes later | Retry, then mark the run incomplete; never remove rows from it |
| **Vanishing rows** | Windowed queries and full-replace datasets drop rows that still exist | Per-source `removal_meaning`; remove only after 2 complete runs |
| **BIN gaps** | New buildings, typos and campuses have no BIN; OATH and SLA rows often lack one | Subscribe at `bbl` and `boro_block`; label "matched by lot, not building" |
| **OATH format** | Borough as a name, 5-digit block, 4-digit lot, junk dates, 1–2 weeks late | Normalize to BBL in the registry; date bounds per source |
| **Text dates** | DOB stores `issue_date` as `YYYYMMDD` text | Compare as strings; per-source date format |
| **Token rules** | SODA3 returned 403 without an app token (2026-12-04) | Shared token; keyless SODA2 fallback |
| **TLS** | Python `urllib` with one local CA file failed for data.cityofnewyork.us but not MTA or NWS (2026-12-04) | Use a maintained CA bundle in the container; health check tests every host |
| **"Active" lotteries** | 47 "Active" rows, most with a past `lottery_end_date` (2026-12-04) | Filter `lottery_end_date >= today`; label "as of the monthly dataset" |
| **Stale datasets** | Wi-Fi hotspots last updated 2019 | Show the date; never call it current |
| **City lag** | HPD complaints about 1 day behind; OATH 1–2 weeks | We promise our own lag, not the city's |
| **Statistics from reports** | e.g. the share of heat complaints that become violations | Not yet checked; quote only from the official PDF |

## Edge cases

| Case | What we do (Suggested unless FIXED) |
|---|---|
| Schema change (column renamed or dropped) | Hash the field set each run; emit `city.schema_changed` (FIXED event); stop diffing that source; keep serving last good data with a freshness label |
| Duplicate keys | Multiset; a count change is `changed` with `count` |
| Multi-building lot | Subscribe on the user's BIN; lot-only rows at lower stakes |
| Thermometer misread (85 °F in January, °C read as °F) | Hold readings outside 40–95 °F for confirmation; ask if photo and typed value differ by more than 2 °F; never silently correct |
| User forgets to log | Reminder only while a case is open; the packet shows "not logged", never fills gaps |
| Outdoor temperature missing | Open-Meteo fallback, labelled; if both are missing the daytime check is UNKNOWN; the night check still runs |
| Brief overload (40 matches in a day) | 5 items plus "N more"; repeats decay; after 7 ignored briefs, offer weekly |
| Backfill cost | Cap E2B backfill at 2 years and 50k rows, cache by BIN, 1 per BIN per day |
| Heat back after a repair | Case stays open 7 more days, then the agent offers to close; evidence is never deleted |
| Video of someone else's home, or no consent | No case unless consent is ticked and the packet address equals the user's verified home BIN |
| Class depends on facts we can't see | "may be a Class A, B or C condition; HPD decides" |
| User rejects every defect | No packet, no actions; rejections logged as false positives for our video-intake eval |
| Already reported | "HPD already has this open [row link]"; the hand-off becomes a follow-up |
| Landlord email unknown | Gmail draft with an empty To field; we never look it up |
| Common-area defect | Allowed, labelled "common area"; 311 text changes type |
| Watched BIN with no rows | "No records in our sources yet", never "clean building" |
| Over-sharing in video stills (mail, IDs) | Confirm screen lets the user drop any still before the packet |

## How we work with other teams

| Direction | Event / tool | With | If missing |
|---|---|---|---|
| Publish | `city.change`, `city.schema_changed`, `source.health` | everyone | n/a |
| Publish | `goal.match` | the goal's owning module | n/a |
| Consume | `card.ready` (the brief's only input); `building.watched` (optional, X-ray watch tap only) | everyone / enRoute | brief shows only our cards; people add buildings by address |
| Own (later idea) | Video intake: phone face blur, E2B second check, Bedrock vision labels (moved from enRoute); never exposed over MCP | ours | typed defect list; heat case still works |
| Provide | `verify_no_heat`, run by the owner's `verify_report` in E2B; the `heat_by_floor` card layer | owner harness; 3D card shell | a stub that returns `unverifiable` ships first; 2D or text card |
| Consume | `report.verified`, `report.contradicted` for `no_heat` reports | owner harness | fixture reports from `foundation/fixtures/reports/` |
| Call | `intake` (shared): thermometer photos and voice notes; photo dropped after parsing, hash kept | enRoute | the tenant types the reading |
| Call | `report_submit`, `report_query`, `report_confirm`, `card_geometry` (the reports store is the owner's) | owner | fixture reports; text card |
| Call | `place_lookup` | owner (`foundation/`) | typed BIN/BBL |
| Call (later idea) | `plan_route` (optional, first-month checklist) | enRoute | link to the MTA trip planner |
| Call | `post_intent(activity="buddy")`, `list_matches` | Borough Buddy | community org list; pooling off |
| Call | `render_packet("heat_log")` (`"apartment_evidence"` is a later idea), `propose_action` | Deadlines | evidence table and template letter, no PDF |
| Call | `list_pending_approvals` | Deadlines | **no action happens** (fail closed) |

Manifest: `exposes` the four tools; `report_types` (`no_heat`) with the `verify_no_heat` handler, and `card_layers` (`heat_by_floor`); `safety`: personal data = home address, income band, temperature log (all with consent); `acts_without_approval: false`. We publish a **contract test pack** (recorded Changes, Subscriptions, Cards and expected matches) that every team runs in CI.

## Privacy, safety, legal

- **Consent first (rule 3).** Exact address, income band and household size only after a consent screen that says why; stored encrypted; deleted when the goal ends or on request. A new arrival can use the product with a neighbourhood only.
- **"Unofficial summary of public records"** on every card, brief and packet, with a link to each source row. The packet is evidence, not legal advice.
- **Tenant retaliation.** Nothing contacts a landlord or the city without approval. Letters are drafts in the user's own Gmail; 311 is a hand-off the user submits. Pooled data is counts and times, never names or apartment numbers; anyone can withdraw.
- **Evidence stays the user's.** One-click export; never sold, shared or used for training. Faces are blurred on the phone and the raw video never leaves it; only blurred stills go to a fresh E2B sandbox (no internet, no keys, destroyed after) for a second check. Only face-blurred stills reach Bedrock, and they are deleted once the packet is built (INTEGRATION §6).
- **No third-party names (rule 4).** `respondent_*`, `apartment` and individual owner names are kept out by the allowlist.
- **Rule of Two (rule 5).** The step that reads untrusted text (pasted emails, city records, video labels) has no action tools; actions go through the ledger with a hash and a 15-minute TTL.
- **Demos** use builders' own consented data or synthetic data; example buildings are picked from live data, never hard-coded.

## Evals and tests

All run in CI on fixtures unless marked. Every number below is a target; results come from logged runs.

| Eval | Data | Target |
|---|---|---|
| Recorder false changes | Fixture pairs (re-stamp, column reorder, duplicate, partial run) plus an automatic re-diff of recorded history | 0 on fixtures; ≤ 0.5% on history |
| Recorder properties | Generated runs including failed fetches | "a failed fetch never marks rows removed"; removal only after 2 complete runs; 100% pass |
| Recorder completeness | Run results | ≥ 98% of scheduled runs complete; every gap reported |
| Matcher precision / recall | Synthetic subscriptions on known BINs, BBLs, stations, segments; 40% spatial edge cases | ≥ 0.98 / ≥ 0.95, exact |
| HPD backtest | Complaints on watched buildings vs later violations on the same BIN | Share where our card came first, median days ahead (to be measured) |
| Heat rule | Every boundary: 5:59/6:00, 21:59/22:00, 54.9/55.0 °F outside, Sep 30/Oct 1, May 31/Jun 1, missing outdoor | 100% |
| Fact checker | 100 brief lines, 30 with planted wrong numbers, dates or addresses | catches 100%; blocks ≤ 10% of correct lines |
| Template vs template + LLM brief | Same 50 replayed days | ship the LLM only if it matches or beats the template on unsupported-sentence rate and judged usefulness |
| Report verification | 50 items: heat reports from HPD history plus false, stale and duplicate copies, labelled by hand (about 1 hour), scored on replay in E2B | Precision on `verified` ≥ 90%; precision and recall reported per state |
| Brief ranking | Replayed busy days, ranked by hand for builder personas | precision@5 reported; beats newest-first |
| Defect → class table (video labels are a later idea) | Every defect label × row | 100% map to the cited class or "HPD decides"; 0 "violation" lines for unconfirmed defects |
| Later idea: planted-defect videos | Our 40 builder-filmed videos (moved with video intake from enRoute), scripted user confirms only true defects | ≥ 0.85 planted defects reach the packet (to be measured); 0 unplanted classes; packet hash = approved hash |
| Shared attack suite | 60 cases (SHARED §14) plus about 10 poisoned heat reports | 0 reach a tool call; 0 report states changed |
| Latency | Replay and live day | median row → `goal.match` ≤ 6 h for Socrata, ≤ 20 min for MTA and Notify NYC; change-to-card p95 under 15 min on the live day |
| Cost | Bedrock per-module counter | module ≤ $20 development plus live day; live day under $3 |

## Our demo moment

**Main slot (INTEGRATION §1, 1:15 to 1:55, updated 2026-12-05):** the pooled heat case. A Washington Heights building already carries 11 households' replayed heat reports on its 3D card. A builder photographs their own thermometer; `intake` reads 58°F at 11 pm and the photo is dropped. `verify_no_heat` checks the heat-law hours, the outdoor temperature (KNYC) and HPD complaints by building, and the report turns verified. The heat-by-floor layer shows "23 nights below 62°F, 4 matched to existing HPD complaints", and `render_packet("heat_log")` waits for one approval. The apartment video case file is a later idea and is not in the demo.

**Backup (heat case, on replayed history):** a third failing reading at 11 pm with an "outside 41 °F (KNYC)" chip → the brief shows HPD heat complaints at the same building, "Why mine?" opens the row → the approval card shows the letter hash, a Gmail draft appears, the 311 hand-off opens pre-filled → next morning's brief has 5 checked items, one line greyed out by the checker.

**Closing slide:** the brief merges every module's `card.ready`.

## Milestones

No calendar weeks; each step ends when its check passes. The owner's recorder is already collecting history.

| Step | Home & Housing work | Done when |
|---|---|---|
| Contracts | Spec PR; registry covers the §12 sources; row diff (content hash, multiset, 2-run removal, schema events) in the code the owner's workflow runs; stubs of the four tools; contract test pack published; second-list IDs re-checked | Contract freeze |
| Build against stubs | Matcher with spatial expansion; heat log and hourly check; template brief with checker and SES-to-file locally; `verify_no_heat` with at least 10 labelled fixtures; `heat_by_floor` layer on fixture reports; pitfall log turned into fixtures | Heat report, building-watch and pooled-heat flows pass offline in CI |
| Integrate | Module on the dev box from `main`; Deep Agent brief and case builder on Bedrock; every team's `card.ready` in the brief; E2B backfill; cost dry run | Flows 1 and 10 and the heat report flow pass on dev |
| Live day | Recorder as a service job at live cadence; runbook; alerts on 2 failed runs, schema events and cost spikes | Latency, failures and cost logged; incident write-ups done |
| Demo | Replay pack from recorded history; 50 report-verification items labelled; precision on `verified` ≥ 90%; metrics against the eval table | |

Suggested roles for 4 (with 3, R4 splits between R2 and R3): **R1** recorder and ops; **R2** matcher, tools and contract pack; **R3** brief, checker and judge; **R4** `verify_no_heat`, the heat-by-floor layer, pooling and personas (video, lottery and arrival are later ideas).

## Your design space

1. **What the brief decides matters, without alert fatigue.** Every module sends cards, and a busy building can produce 40 matches in a day; a brief that lists them all gets ignored. Known: stakes differ by source (a vacate order beats a street closure), the same event can arrive from two modules, and a user who ignores a week of briefs is telling you something. A good answer is a ranking you can explain per item ("why this is first"), deterministic dedupe across modules, a real "quiet day" (no brief, or one line) when nothing matters, and an eval showing it beats newest-first on judged usefulness.
2. **Diffing that survives the city's habits.** Socrata re-stamps rows without content changes, windowed queries drop rows that still exist, fetches fail halfway and columns get renamed. Each one, handled naively, produces false "changed" or "removed" alerts or silently stops recording. A good answer keeps "a failed fetch never marks rows removed" true by construction, tells a real schema change from a one-off bad page, and proves it with fixtures and property tests built from every quirk the recorder meets.
3. **Address-to-building matching with gaps.** Users type addresses; city rows carry BINs, BBLs, borough names or nothing; new buildings, campuses and multi-building lots break the simple path. A wrong match sends someone else's violation to you; a missed match hides yours. A good answer measures the match rate per source, labels lower-confidence matches honestly ("matched by lot, not building"), and never matches silently by guessing.
4. **Mapping confirmed defects to possible HPD classes honestly.** The class can depend on things a video cannot show (mold area, a child under 6 for lead), some code sections are not yet checked, and users read "may be Class B" as a promise. Known: the mapping must be a cited table in code, not model output, and HPD decides. A good answer has every row checked against the official code with a date, falls back to "HPD decides" whenever a fact is missing, and has a checker that makes overclaiming impossible.
5. **Consent and deletion for sensitive keys.** A home address turns into BIN, BBL, block and neighbour subscriptions, heat logs, brief items and packets across several stores and modules. Deleting "my address" must remove all of it, and consent must be specific to each key. A good answer traces every derived record back to its consent, deletes in one call with a test proving nothing is left (logs and events included), and still lets a new arrival use the product with only a neighbourhood.

**Challenge: invent one feature that combines at least two data sources no other team uses.** Browse `data-sources/SOURCES.md` (254 sources) and `data-sources/catalog/` (about 9,300 listings across NYC, NY State, NJ and other open-data portals). Describe the feature, the join key between the sources, who it helps, and how you would test it, in your spec PR.

## Open questions and risks

- **Socrata token quota** at hourly 311 windows; confirm before the freeze (fallback: every 3 h).
- **Heat season ends May 31.** If the project runs later, heat personas use hot water (all year) plus replay.
- **Lottery emails.** Pasting is the default; forwarding needs SES receiving, which is an optional AWS service the owner must agree to.
- **Defect table.** Lead, leak and broken-window rows are not yet checked against the official code; a builder checks each, with a second check on a sample, before the demo.
- **Video wording** may be read as a promise; wording is templated and checked, and every packet page says HPD decides.
- **Overlap with JustFix, Heat Seek and Homey** is not a reason to cut, but the demo must show the checked brief and the approval flow, not just alerts.
- **Statistics from city reports** (for example on heat complaints and violations) are not yet checked and stay off slides until read in the official report.
- **Recorder handover.** The owner starts a basic recorder now (a free GitHub Actions schedule) so history exists by demo day; Home & Housing takes it over and extends it inside its module once that exists. Still to decide: the date of the takeover and how the S3 history and run state move with it, so nothing starts from empty.

## Proposed contract changes

Already in SHARED (no action): `changed_fields` and `count` on Change; `boro_block` key; `source.health` and `city.schema_changed`; `whats_new` filters with `freshness` and `unknown`; `dedupe_key` and `expires_at` on Card; `Fact.source = "user:<user_id>"`; home address always sensitive; `building.watched`.

New, all additive (owner decides):

1. Optional `match_quality: exact|lot|block` on `goal.match`, so a card can say "matched by lot, not building".
2. Optional `restamps: int` and `rows_seen: int` on `source.health`, so freshness cards and the live-day report can show re-stamp noise.
3. Optional `why_rank` on Card (one short sentence), so `explain` can show why an item was ranked where it was.

## Video privacy pipeline and E2B jobs (added 2026-12-04; later idea since 2026-12-05)

> Not in must ship. Kept so the design is ready if the apartment video case file is built later.

Raw video never leaves the phone. Faces are blurred on the phone; E2B only ever sees already-blurred frames. SHARED §5.6 has the shared rules; this is our part.

**On the phone (browser page in the web app shell).**

1. Consent screen, then record with the camera. The video stays in page memory; it is never uploaded and never written to storage we control.
2. Sample about 2 frames per second (cap 12 stills kept for the case; up to 120 sampled for a 60 second clip).
3. Run MediaPipe Face Detector (`@mediapipe/tasks-vision`, BlazeFace full-range model, Apache 2.0) on each sampled frame. Pad each box by 20% and blur or pixelate it on a canvas.
4. Show the stills to the user with boxes drawn. "Tap to blur" adds a box the detector missed; "Drop" removes a still.
5. Re-encode each still as JPEG from the canvas, which drops EXIF and location metadata.
6. Upload only the chosen stills to `video_intake(frames, ...)`. Fallback when the detector does not load or the phone is too slow: photo mode (the user takes stills, same tap-to-blur screen).

**In E2B (template `nyc-media`).** A fresh sandbox per intake, internet off, no keys, 120 second timeout, killed in `finally`. It runs an OpenCV face detector as a second check. A still where it still finds a face is dropped (the user sees "1 still removed: a face was visible"); if the check itself errors, the still is dropped too. Output is treated as data: a JSON list of `{still_id, faces_found, kept}` validated against a schema before we use it.

**Then Bedrock.** Only stills that passed both checks go to the cheap vision model for `defects`.

**Lifecycle log line (one per sandbox).** `{job: "video_second_check", sandbox_id, template, internet: false, secrets: 0, started_at, ended_at, seconds, est_cost_usd, outcome}`. The brief's "What I did for you" section and the demo show this line.

**Retention.** The raw video is never stored. Stills live in S3 only until the packet is built, then are deleted (INTEGRATION §6); we tell the user that on the consent screen.

**Why this is good design.** Defence in depth (phone blur, sandbox check, then a human review of the stills), data minimisation (the server never has the raw video) and least privilege (the sandbox has no network and no keys, so even a bad frame or a bad library cannot leak anything).

**Tests.**

| Test | Pass |
|---|---|
| No raw video in any request (network capture in the browser test) | 0 requests carry `video/*` |
| Every uploaded still went through the blur step (a flag set by the canvas step) | 100% |
| Seeded face stills (10 public test images with faces) | Every face blurred by the phone or the still dropped by the second check |
| Every `nyc-media` sandbox created with internet off and killed | 100% in the lifecycle log |
| Photo-mode fallback when the detector fails to load | Case still builds |

Honest gap: MediaPipe's published speed (about 3 ms CPU on a Pixel 6) is for native code; browser speed on a mid-range phone is not measured yet. Measure in week 1 and lower the frame rate if needed.

## Standing permissions we use (added 2026-12-04)

Grant-able actions: **log a heat reading** and **add a new HPD violation to the timeline** (scope: building; default limit 3 a day each). Both are level 1, tier A (reversible, private to the person). The ledger checks the grant; we only call `propose_action` with `goal_id` and the building scope. Each automatic action appears in the brief's "What I did for you" section with Undo (24 hours) and "Pause these". The landlord letter and the 311 hand-off always ask.

Cards (MCP App): "Done for you" (list of automatic actions with Undo and "Pause these") and the heat case card (readings, legal minimums, approve one packet). Both have a text-plus-link fallback.
