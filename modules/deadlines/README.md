# Deadlines & Licences — checkpoint

Branch: `food-carts` · module: `deadlines` · checkpoint: 2026-12-07

## Working now

- `verification.py`: `verify_summons(report, inputs)` checks a keyed summons hash and claimed hearing date against a complete OATH snapshot no older than two days. Exact agreement is `verified`; an exact summons match with a different date is `contradicted`; missing, ambiguous, stale, or malformed data is `unverifiable`. It returns an OATH source row and snapshot time for a usable match. It accepts only sanitized data and makes no network call.
- `ledger.py`: process-local `Ledger` supports proposal, pending list, approval or rejection bound to a preview hash, 15-minute expiry, grants scoped to a calendar, goal or building, automatic action caps, pause controls, Undo, and a simulated receipt. It only accepts tier A `hearing_reminder`; approval does **not** create a real calendar event.
- `service.py` and `manifest.json`: host discovery entry points for the offline tools and summons verifier. `decide` and `create_grant` are marked `web_only`; the host must enforce that access.
- `playbook.py`: `oath-never-default` derives a hearing deadline from fresh, dated OATH evidence. It derives a possible 75-day request window only for a confirmed default with no prior reopening request, using OATH's [missed-hearing FAQ](https://www.nyc.gov/site/oath/hearings/missed-hearings-default-frequently-asked-questions.page), checked 2026-12-07. The person must still use OATH's form; OATH decides. `deadlines_for` reads the process-local results.
- `test_verification.py` and `test_ledger.py`: offline tests, including ten synthetic labelled summons cases. Recorded OATH replay fixtures are still needed.

Run from the repository root:

```bash
python3 scripts/check_modules.py
python3 scripts/test.py
```

## Integration contract and boundaries

The owner must authenticate the user and check consent before passing a keyed summons hash to this module. The OATH adapter must HMAC summons numbers with a secret held outside the sandbox and supply only `key_hash`, `hearing_date`, and opaque `row_ref` per row. No raw number, photo, name, or secret belongs in fixtures or this module. `verify_summons` accepts `report` with `report_id`, `kind=summons`, `subject_key={type:summons_number,value:hmac-sha256:...}`, and `claim={field:hearing_date,value:YYYY-MM-DD}`. `inputs` needs `now`, `fetched_at` (timezone-aware ISO timestamps), `complete`, and `rows`.

The ledger is an offline stub. Do not expose `decide` or `create_grant` to MCP or treat its simulated receipt as a completed reminder. Their caller must be the owner's authenticated web shell. `pause_autonomy(..., False)` likewise requires the web shell. There is no durable storage or real executor yet.

## Next work

1. Build and test the trusted OATH snapshot adapter, recording all status/result values, and run this check in the owner's E2B harness. Source dataset: `jz4z-kudi`.
2. Add replay scoring (precision/recall), poisoned report cases, and a larger labelled fixture set. The current score fields are explicitly unknown.
3. Extend the initial `oath-never-default` date engine with persistent deadline tracking, overnight rechecks, `deadline.due`, a lead-time backtest, and the hearing card. Recheck OATH's rule text before any live release.
4. Replace the ledger stub with durable, idempotent storage and a real app-calendar executor; add events, authenticated card decisions, and host-enforced grant creation and resume. The current grants and Undo only change simulated in-memory state.
5. Add cited `hearing_checklist` and `heat_log` PDF packets. Integrate with the owner and other teams; require consent for any real summons data.

The approved scope is in [`specs/food-carts.md`](../../specs/food-carts.md); fixed shapes and tool signatures are in [`plan/SHARED.md`](../../plan/SHARED.md). Keep code changes inside `modules/deadlines/` on this branch.
