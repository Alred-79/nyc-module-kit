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

1. Wire the trusted OATH adapter to a consent-checked fetch in the owner host, record the dataset's status/result values, and run verification in E2B. Source dataset: `jz4z-kudi`. The adapter currently accepts host-supplied rows only.
2. Add real-history replay scoring (precision/recall), poisoned report cases, and a larger labelled fixture set. The current score fields are explicitly unknown; synthetic fixtures must not be reported as replay performance.
3. Extend the initial `oath-never-default` date engine with persistent deadline tracking, overnight rechecks, bus publication of `deadline.due`, a historical lead-time dataset for the backtest, and the hearing card. Recheck OATH's rule text before any live release.
4. Replace the ledger stub with durable, idempotent storage and a real app-calendar executor; add events, authenticated card decisions, and host-enforced grant creation and resume. The current grants and Undo only change simulated in-memory state.
5. Integrate PDF rendering with E2B and S3, add full packet layouts and source mapping for Home & Housing's heat facts, and require host-checked consent for any real summons or temperature data.

The approved scope is in [`specs/food-carts.md`](../../specs/food-carts.md); fixed shapes and tool signatures are in [`plan/SHARED.md`](../../plan/SHARED.md). Keep code changes inside `modules/deadlines/` on this branch.
