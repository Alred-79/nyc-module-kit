# Deadlines & Licences — checkpoint

Branch: `food-carts` · module: `deadlines` · checkpoint: 2026-12-07

## Working now

- `verification.py`: `verify_summons(report, inputs)` checks a keyed summons hash and claimed hearing date against a complete OATH snapshot no older than two days. Exact agreement is `verified`; an exact summons match with a different date is `contradicted`; missing, ambiguous, stale, or malformed data is `unverifiable`. It returns an OATH source row and snapshot time for a usable match. It accepts only sanitized data and makes no network call.
- `ledger.py`: process-local `Ledger` supports proposal, pending list, approval or rejection bound to a preview hash, 15-minute expiry, grants scoped to a calendar, goal or building, automatic action caps, pause controls, Undo, and a simulated receipt. It only accepts tier A `hearing_reminder`; approval does **not** create a real calendar event.
- `service.py` and `manifest.json`: host discovery entry points for the offline tools and summons verifier. `decide` and `create_grant` are marked `web_only`; the host must enforce that access.
- `playbook.py`: `oath-never-default` derives a hearing deadline from fresh, dated OATH evidence. It derives a possible 75-day request window only for a confirmed default with no prior reopening request, using OATH's [missed-hearing FAQ](https://www.nyc.gov/site/oath/hearings/missed-hearings-default-frequently-asked-questions.page), checked 2026-12-07. The person must still use OATH's form; OATH decides. `deadlines_for` reads the process-local results.
- `due_events` returns unacknowledged `deadline.due` payloads for dates within seven days. The owner host must publish each payload, then call `ack_due` only after successful delivery. This checkpoint has process-local deduplication only.
- `oath_adapter.py`: a trusted-host boundary that keeps only consented OATH rows, hashes the ticket number, and drops all other columns before verification. It must run outside E2B because it needs the HMAC secret. It expects the official dataset fields `ticket_number` and `hearing_date` ([dataset schema](https://data.cityofnewyork.us/d/jz4z-kudi), checked 2026-12-07).
- `fixtures/synthetic_summons_cases.json` and `evaluation.py`: ten persisted synthetic cases with expected states. These are a smoke test, not a real-history replay score.
- `backtest.py`: computes observed hearing lead time from sanitized first-seen snapshots, with New York dates, duplicate suppression, and explicit unknowns. No historical snapshots are included yet, so no performance claim is available.
- `packets.py`: validates a small allowlist of fact fields and renders text-only `hearing_checklist` and `heat_log` PDFs with ReportLab for offline visual previews. Caller-supplied URLs and consent markers are **not proof**; the token-facing `service.render_packet` fails closed until the owner provides a trusted fact resolver, E2B rendering, and S3 storage. Install `modules/deadlines/requirements.txt` for local previews. Synthetic hearing and heat PDFs were rendered and visually inspected on 2026-12-07.
- `sandbox_runtime.py`: a tested E2B packet lifecycle wrapper that requests the `nyc-pdf` template, creates a fresh sandbox with internet off, enforces a 60-second maximum, kills it in `finally`, and records one lifecycle result. It is not yet wired to packets and has only been exercised with a fake SDK sandbox; live E2B credentials and a built template are still needed.
- `packet_pipeline.py`: a host-configured path from owned fact resolution to an E2B PDF callback and user-scoped artifact storage. It rejects caller-supplied citations, invalid PDFs, and inline PDF data in the tool result. The owner must install real resolver, renderer, and S3 callbacks at startup; `service.render_packet` still fails closed until then.
- `pdf_validator.py`: PDF syntax parsing runs in a separate process with a five-second wall timeout and three-second CPU limit; Linux production hosts also enforce a 256 MiB address-space limit. macOS preview checks have the time limits only. Parsing is validation, not a security sandbox.
- `test_verification.py` and `test_ledger.py`: offline tests, including ten synthetic labelled summons cases. Recorded OATH replay fixtures are still needed.

Run from the repository root:

```bash
python3 scripts/check_modules.py
python3 scripts/test.py
```

## Integration contract and boundaries

The owner must authenticate the user and check consent before passing a keyed summons hash to this module. The OATH adapter must HMAC summons numbers with a secret held outside the sandbox and supply only `key_hash`, `hearing_date`, and opaque `row_ref` per row. No raw number, photo, name, or secret belongs in fixtures or this module. `verify_summons` accepts `report` with `report_id`, `kind=summons`, `subject_key={type:summons_number,value:hmac-sha256:...}`, and `claim={field:hearing_date,value:YYYY-MM-DD}`. `inputs` needs `now`, `fetched_at` (timezone-aware ISO timestamps), `complete`, and `rows`.

The ledger is an offline stub. Do not expose `decide` or `create_grant` to MCP or treat its simulated receipt as a completed reminder. Their caller must be the owner's authenticated web shell. `pause_autonomy(..., False)` likewise requires the web shell. There is no durable storage or real executor yet.

The token-facing `service.propose_action` forces `proposed_by=outside_ai`, so it always asks even when a grant exists. The owner must add a trusted module-call path that stamps provenance rather than accepting it from a caller. The token-facing `service.run_playbook` returns only an unverified, nonpersistent hearing preview; a trusted owner path must connect verified OATH evidence before recording deadlines or showing a default reopening window. `resume_autonomy` is marked `web_only` and requires host enforcement.

## Next work

Latest validation: 47 deadlines tests passed with the optional PDF dependencies installed, including a real generated PDF and a corrupt PDF rejection. The standard package-free test run skips the optional parser integration test. Both review agents identified the missing concrete E2B renderer as the next implementation priority. Fact ownership, consent, S3 storage, and live sandbox credentials still require owner integration. Storage callback failure may leave an orphan artifact; host storage must support cleanup/reconciliation.

1. Wire the trusted OATH adapter to a consent-checked fetch in the owner host, record the dataset's status/result values, and run verification in E2B. Source dataset: `jz4z-kudi`. The adapter currently accepts host-supplied rows only.
2. Add real-history replay scoring (precision/recall), poisoned report cases, and a larger labelled fixture set. The current score fields are explicitly unknown; synthetic fixtures must not be reported as replay performance.
3. Extend the initial `oath-never-default` date engine with persistent deadline tracking, overnight rechecks, bus publication of `deadline.due`, a historical lead-time dataset for the backtest, and the hearing card. Recheck OATH's rule text before any live release.
4. Replace the ledger stub with durable, idempotent storage and a real app-calendar executor; add events, authenticated card decisions, and host-enforced grant creation and resume. The current grants and Undo only change simulated in-memory state.
5. Integrate PDF rendering with E2B and S3, add full packet layouts and source mapping for Home & Housing's heat facts, and require host-checked consent for any real summons or temperature data.

## Repository workflow issue (outside this team's folder)

On 2026-12-07, recent `check` pull-request runs passed, while `watch` runs on `pull_request_target` failed at startup with zero jobs (example [run 47831117108](https://github.com/Alred-79/nyc-module-kit/actions/runs/47831117108)). [GitHub's Actions policy](https://docs.github.com/en/actions/concepts/about-actions-policies) began blocking `pull_request_target` by default in public repositories on 2026-12-02. This is the likely source of the "run failed at start" emails; the bot script never executes. A maintainer should replace the `pull_request_target` trigger in `.github/workflows/watch.yml` on `main` with:

```yaml
  workflow_run:
    workflows: [check]
    types: [completed]
```

The bot already scans all open PRs, and the 30-minute schedule remains as a fallback. Verify a new PR update produces a successful `watch` run. The alternative is an explicit repository Actions event policy permitting `pull_request_target`, which carries a larger security surface. The team branch may only change `modules/deadlines/`, so this workflow change must be made by the repository maintainer on `main`.

The approved scope is in [`specs/food-carts.md`](../../specs/food-carts.md); fixed shapes and tool signatures are in [`plan/SHARED.md`](../../plan/SHARED.md). Keep code changes inside `modules/deadlines/` on this branch.

### Startup watch fix prepared (2026-12-07)

Replaced the blocked `pull_request_target` trigger with `workflow_run` after `check` completes in `.github/workflows/watch.yml`, at the user’s explicit request. Checkout remains pinned to `main`; no triggering-run artifacts are consumed. The schedule, main push and manual triggers remain. This must merge into main before it can fix live runs; a successful hosted run is still unverified. Local module validation and all 90 discovered tests completed successfully (one optional PDF integration test skipped). Existing uncommitted `sandbox_runtime.py` and `e2b_packets.py` work was preserved and is not part of this fix.

### Reviewed packet adapter checkpoint (2026-12-07)

Completed the pre-existing `e2b_packets.py` and `sandbox_runtime.py` work: fixed-code rendering uploads JSON separately, uploads the module layout, checks output metadata before downloading, returns PDF bytes plus a sandbox receipt, and hashes inputs/outputs in the lifecycle log. The adapter can now be loaded by absolute path from the repo root. Fixed wrapped PDF lines overflowing the bottom margin.

Two independent review stages ran: a spec reviewer identified host import, file-I/O test coverage, pagination, and missing template gaps; a third agent audited that review and confirmed the remaining template blocker. Regression tests now cover root-context loading, wrapped pagination, upload/metadata/download failures, oversized and malformed output, data/code separation, cleanup, and single failure logs. Latest package-free checks: 98 tests discovered, 97 passed, one optional PDF integration skipped; module validation passed.

**Next usable-product step:** supply the version-pinned `nyc-pdf` Dockerfile/template build recipe required by SHARED §5.6, including English/Spanish/Chinese fonts, then exercise this adapter with live E2B and trusted owner fact/storage callbacks. No live template, credentials, or S3 integration was provisioned in this checkpoint. Do not present fake-sandbox test results as live rendering. After packets, prioritize the durable ledger and a trusted verified-report-to-reminder flow over visual polish. Keep approval and grant enforcement in the authenticated host.

### Durable reminder storage checkpoint (2026-12-07)

Added `durable_ledger.py`, a SQLite-backed local ledger selectable by setting `DEADLINES_LEDGER_PATH` before the service loads. Approval and a local calendar event are committed in one SQLite transaction; the calendar record survives service restarts and is removed on Undo. The local entry is not an OS calendar integration and does not send notifications. The DB parent directory must already exist with mode 0700; the DB is enforced as mode 0600. Unsupported grant limit keys are rejected.

Tests cover persistence through approval/restart/Undo, per-user calendar visibility, and time-zone/future-date validation. Current checks: 59 deadlines tests (58 pass, one optional PDF test skipped); module validation passes. Two-stage review confirmed the transaction structure and identified remaining spec gaps: extend tests for expiry across restart, concurrent/double approval, rollback on execution failure, and persistent grant/cap/pause/kill-switch behavior. The full ledger still needs durable `action.*`/`grant.changed` outbox events, a separate Undo Action, authenticated web/card host wiring, and a persistent deadline engine. Treat this as a durable local primitive, not a finished user-facing reminder flow.

### Durable ledger outbox checkpoint (2026-12-07)

Added a SQLite outbox committed atomically with ledger state. `pending_events()` returns stable IDs and events until the host successfully publishes each event and calls `ack_event(id)`; delivery is at least once, so host handlers must deduplicate by event ID. Action status transitions and grant creation/revocation are recorded. Outside-AI proposals now also produce `action.proposed`; provenance still prevents grant execution.

Validation: 62 deadlines tests (61 passed, one optional PDF test skipped); repository suite passed. Two-stage review confirmed the outbox transaction and caught the outside-AI visibility gap, which is fixed. Still incomplete: grant expiry scheduler and `grant.changed: expired`, a host dispatcher, persistent pause status surfaced to users, separate Undo Action, and full auth/UI integration. The product is still not complete.

### Scheduler expiry hook (in progress, 2026-12-07)

Added `DurableLedger.expire_due()` as a host scheduler hook. It marks timed-out pending actions expired and due grants expired, persisting those transitions with `action.expired` and `grant.changed: expired` outbox records in the same SQLite transaction. This is not yet registered in `service.py` jobs because the owner host scheduler contract must invoke it. Two-stage review of this iteration is pending; add clock-advance/restart tests before relying on it.

### Expiry scheduler completion (2026-12-07)

`service.jobs` now registers `expire_ledger_items` every minute. In durable mode it expires proposed actions and grants at the exact TTL boundary, stores transitions with `action.expired` and `grant.changed: expired` outbox events atomically, and returns both transition counts. Tests cover restart, exact boundary and idempotent repeated sweeps. Two-stage review confirmed this milestone; the third-stage audit confirmed the second review. Latest suite: 64 deadlines tests (63 passed, one optional PDF test skipped).

Still required for this milestone to reach users: owner host must drain `pending_events()` into the shared bus and call `ack_event()` only after successful publish. The job does not itself publish. Approval cards/runs and pause/kill-switch visibility also remain host integrations.

### Host outbox dispatch checkpoint (2026-12-07)

The module now accepts a trusted host publisher via `install_event_publisher(topic, payload, event_id)`. `dispatch_ledger_events` runs every 10 seconds in durable mode, publishes each pending event, then acknowledges it; publisher failures leave events queued. The callback must preserve `event_id` for receiver deduplication because delivery is at least once. Both configured and unconfigured dispatcher results report the full pending backlog. User pause/resume creates grant change events only for grants still active; the global kill switch still needs host notification.

SQLite connections are explicitly closed and outbox acknowledgments committed. Tests cover event publish/ack, retry after publisher failure, pause/resume, and persistence. Two-stage spec review/audit found and verified fixes for the earlier connection leak, misleading backlog count, and stale-grant resume signal. Latest checks: 67 deadlines tests (66 passed, one optional PDF test skipped); module checks pass. Set `DEADLINES_LEDGER_PATH` to a private persistent path in deployment to activate durable storage and dispatch; the default remains process-local for local compatibility.

### Separate Undo action checkpoint (2026-12-07)

Undoing a hearing reminder now atomically removes its local calendar record, marks the original action `undone`, and adds a separate `undo_hearing_reminder` Action with `undo_of`, hash, receipt, and its own `action.executed` outbox event. Retries after restart return the same Undo Action; undoing an Undo Action is rejected. Two-stage review/audit verified the transaction and idempotency; tests assert exactly one `action.undone` and no duplicate Undo event on retry. The action type is this module's additive extension; no other executor is enabled.

Latest suite: 68 deadlines tests (67 passed, one optional PDF test skipped). Remaining integration work for a user-facing action includes owner authenticated web/card decisions and a calendar UI. The underlying calendar remains app-local data.

### Verified summons reminder hook (2026-12-07)

Added internal `service.handle_verified_summons`: it accepts only a verified summons report paired with the matching `deadlines.summons@0.1.0` Verification, agreement with OATH, a verification ID, and a fresh timezone-aware OATH row reference. It schedules a tier A app-calendar reminder at 9:00 a.m. New York time the day before the hearing, falling back to hearing-day morning when needed. The ledger still decides whether to ask or execute under a grant. The action keeps both report and verification IDs for traceability. Durable retries deduplicate on user, action type, verification ID and calendar inside the same transaction.

The independent spec review caught and fixed a report-state mismatch, naive-time handling, missing verification linkage and replay duplicates. The third-stage audit confirmed those fixes; tests now discover the new service cases. Latest suite: 71 deadlines tests (70 passed, one optional PDF test skipped). This hook proposes the reminder but does not yet persist the deadline in `DeadlineBook` or deliver its deadline event. Only the verified reminder path is connected so far; continue with persistent deadline recording and event delivery.

### Persistent Never Default deadlines checkpoint (2026-12-07)

Verified OATH hearings now persist as keyed `oath_hearing` deadlines in SQLite. `deadlines_for` reads the durable records, filters by the user's key hashes, and recomputes `upcoming`/`due`/`passed` using New York dates. A five-minute job enqueues `deadline.due` events into the same outbox; service-level `due_events` and `ack_due` use durable state in durable mode, while the existing dispatcher publishes and acknowledges after success. Due-event payload status is recalculated when emitted. Same-date re-verification preserves the deadline ID and emitted state; a changed date retires an obsolete undelivered event and creates a new occurrence ID. Past hearings are recorded even when no future reminder can be scheduled.

Review caught and fixed stale-event risk, query routing, status transitions, and a concurrent recording race (`BEGIN IMMEDIATE` before reading prior state). Latest suite: 78 deadlines tests (77 passed, one optional PDF test skipped). Recent passed deadlines remain visible for a 30-day lookback. The owner scheduler/publisher still must be installed in deployment, and only the summons hearing deadline is handled; default/reopening deadline derivation and broader replay history remain follow-up work.

### 75-day window safety checkpoint (2026-12-07)

Closed date-state defects found in independent spec review: a default can no longer be calculated from a future hearing date; older fresh snapshots cannot overwrite newer deadline state; and an in-memory reopening window is removed when newer input no longer confirms a default or confirms a prior request. Added `DurableLedger.retire_deadline()` to atomically remove a stale deadline and any unpublished `deadline.due` event. Tests cover user/key isolation, delivered event history, pending event removal, and dry-run preservation. Focused playbook and durable-ledger suites pass (11 and 21 tests respectively).

This is not yet an end-to-end missed-hearing card. The token-facing playbook remains fail-closed, and no trusted, consent-checked OATH status ingestion is connected to the durable reopening deadline or a once-per-summons card. The current source adapter only sanitizes the hearing date; source status/result vocabulary and proof of prior reopening request must be established from official OATH data before the handler can activate this path. A due event already copied by the publisher can still be in flight while retirement runs; subscribers must recheck the current deadline before acting. Next: add that bounded adapter contract and trusted handler, preserve the FAQ rule metadata, and render the cited, cautious hand-off without submitting a form.
