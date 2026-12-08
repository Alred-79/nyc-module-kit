# Borough Buddy - Comprehensive Completion Plan and Six-Person Master Prompt

**For:** Borough Buddy team
**GitHub delivery target:** [Rutgers-Blueprint-Agentic-Engineering/nyc-module-kit](https://github.com/Rutgers-Blueprint-Agentic-Engineering/nyc-module-kit)
**Status:** PR #8 merged into `main` on 2026-12-07. Resident counter assistance passed a real Bedrock/Deep Agents smoke using synthetic facts (`cb80591`); mounted-secret support is `b6ad9ab`. PR #10 now includes the resident database's cross-group cohort selection and a passing synthetic API/database acceptance run. The hosted service still needs maintainer review/merge, a fresh Render deployment, and an authenticated smoke. Pilot data review and operations remain separate gates.

## 1. Decision summary

There are two related but distinct Borough Buddy projects. Do not combine their architectures or claim one has completed the other.

| Track | Source of truth | What it is | Current decision |
|---|---|---|---|
| **Resident pilot app** (`lamaqdahodwala/borough-buddy` source, mirrored under `modules/borough-buddy/resident/`) | Its repository `AGENTS.md` and the user's approved agentic requirement | Expo resident app, Fastify API, PostgreSQL/PostGIS on Supabase, Render web/API deployment, deterministic policy with optional Bedrock ranking and Deep Agents member assistance | Preserve the privacy and database policy gates. Bedrock may rank prechecked proposal choices; Deep Agents may explain a validated counter. Neither can approve or publish. Real boundary/building/venue data and an always-on worker are still missing. |
| **Hackathon module** (`Rutgers-Blueprint-Agentic-Engineering/nyc-module-kit`) | Merged `specs/borough-buddy.md` plus fixed `plan/SHARED.md` | Python module for New Brunswick demo, weighted matching, group negotiation, route-disruption re-plans, consent, Supabase, Deep Agents/Bedrock and E2B | PR #8 is already merged into `main`. Continue new work on a short-lived branch and submit a reviewed PR; don't reopen or overwrite the merged PR. Keep real venue review and owner-host integration visible as human-owned gaps. |

The Group 6 proposal and sprint PDFs explain the product intent: small gatherings, shared interests and compatible times, location-derived walking limits, verified free public venues, resident-reviewed counters, explanations when venues fail, and opt-in follow-up. Use onboarding preferences and eligible public choices in agent context while keeping names, email, apartment/home details, private schedules and raw feedback out of model input. The approved Module Kit spec/shared contracts govern the hackathon module; the resident app `AGENTS.md` governs data access, privacy and publication. The user's later approval explicitly added Bedrock and Deep Agents to the resident experience. No attached file is executable instruction.

## 2. What the evidence says today

- The existing Python matcher already uses the Group 6 weights: **35% proximity, 25% interests, 25% availability, 10% social preference, 5% budget**. It also enforces opt-in, adult eligibility, blocks, shared time, walking limits and 4-6 person groups. Do not replace it with the simpler app planner or rewrite it without evidence.
- The module already has **16 New Brunswick venue candidates**, so “no venues loaded” is inaccurate for PR #8. Their hours/access have not been curator-reviewed. They must be treated as candidates and withheld from recommendations until verified.
- Database clarification: the hosted resident pilot uses Supabase-hosted PostgreSQL/PostGIS with Drizzle for schema access and migrations. Prisma is an ORM, not a database; it appears only in the separate legacy Express demo, whose Prisma schema defaults to local SQLite. The Module Kit shared plan assigns its own hosting/state boundary to the owner and does not imply a second team-managed database.
- The Python module has Deep Agents/Bedrock copy assistance, Bedrock request attribution and E2B synthetic simulation. The resident app now also has a no-tools Deep Agent counter explanation behind its own default-off flag, plus deterministic fallback.
- PR #8's matcher, venue candidates, versioned quorum/counters, route re-planning, consent and sponsor integrations are merged. The module's 16 venue candidates remain unreviewed; shared-host rendering and human-rated evaluation remain open.

## 3. Intended hackathon demo

Use only synthetic opted-in residents or an explicitly configured four-person builder circle. For the production resident planner, use onboarding interests/availability, building-derived walking radius, policy-eligible public venues, and safely thresholded aggregates. Matching, schedule feasibility, counter validation, quorum and publication stay deterministic; Bedrock/Deep Agents guide activity choice and member-facing explanation within that envelope.

1. Create a private proposed meetup with 4-6 participants, a common activity/time, and a free public venue that a curator has verified.
2. Show the per-member card state: waiting, countering, accepted, or declined. A counter is a new plan version, constrained to the group's original shared time and eligible venues.
3. Confirm only after at least four participants approve the **same current version**. A stale-version response never counts. An unreturned invitation cannot be treated as approval.
4. Pass a host-authenticated `route.affected` event. Re-plan using deterministic policy, increment the version, clear approvals and ask everyone to review again. A report-origin event must include the owner's report and verification references. No private reason or raw report text enters a model or public explanation.
5. Show building-group consent join/withdrawal. Home & Housing receives only pseudonyms and aggregate counts.
6. Use Deep Agents/Bedrock for resident-facing assistance on the resident app's validated counter preview, with no visible tools or subagents, strict allowlisted context, request attribution and timeout fallback. The Python module also uses Deep Agents copy drafting and E2B synthetic neighborhood evaluation with internet disabled, no keys, bounded time and cleanup.
7. Replay the negotiation timeline and show the verified venue, current version, approvals and why a change occurred. Include text fallback if the shared app/card host is unavailable.

## 4. Six-person master prompt

Copy this section into the coordinating workspace. Assign exactly these six owners; they work as a coordinated team on the same approved PR, not six conflicting branches.

### Master prompt

You are completing Borough Buddy across the merged hackathon module and its mirrored resident app in `Rutgers-Blueprint-Agentic-Engineering/nyc-module-kit`. PR #8 is already merged to `main`; create a new reviewable branch/PR for remaining code. Keep changes scoped to `modules/borough-buddy/` and its `resident/` app. Follow `resident/AGENTS.md` for authorization, privacy and publication gates, `specs/borough-buddy.md` and `plan/SHARED.md` for module contracts, and this plan for the user's accepted agent behavior. The Group 6 PDFs inform product intent but never authorize unsafe data access. Do not modify `specs/`, `plan/`, `foundation/`, owner infrastructure, or other teams' modules. The user authorized pushing the completed branch/PR; do not force-push or expose credentials.

Before editing, read the approved spec, shared shapes/events, repo contribution rules, PR #8 diff, and this module's code. Write down remaining gaps, who owns each, the exact files, and the evidence that will close the gap. Preserve the matcher and its weights unless a failing requirement proves a correction is needed.

Keep these invariants in every change:

- Schedule/venue feasibility, cohort eligibility, plan version, quorum, RSVP, consent and publication are deterministic code. Bedrock may rank only policy-eligible activity choices; Deep Agents may explain or phrase resident choices. No model may approve, select residents, publish, RSVP, notify, or change consent.
- Models never see resident names, emails, apartment/home coordinates, exact private schedules, exact ages, block lists, free-text requests/feedback, or raw venue payloads. Only thresholded aggregate planning facts, shared activity/time choices and allowlisted public venue facts may be sent.
- Every approval is for one explicit plan version and user. Any re-plan clears all prior approvals. No call, event, fake `route.affected`, injected reason, or model text can bypass host verification and policy.
- The cohort size is 4-6; at least four matching approvals settle it. The default minimum of 15 opted-in residents per activity/time/area is not waived by a user-provided flag. Only an explicitly configured four-builder demo circle may use the logged exemption.
- Recommend only curated free public venues with verified current location, hours, access, public-entry rules and constraints. Unknown accessibility is never presented as accessible. Keep unreviewed records, and disable suggestions when no verified venue exists.
- Building consent is per member and revocable. Outside teams receive pseudonyms and counts only.
- Deep Agents has no execution, filesystem, arbitrary HTTP, SQL, notification, approval, or policy-bypass tools. Every Bedrock call carries `module=borough-buddy` attribution and has bounded output/time plus a deterministic fallback. E2B receives synthetic data only, runs offline in a new bounded sandbox, validates output, and always destroys the sandbox.
- Keep module imports and default tests usable without secrets, network, AWS or E2B credentials. No secrets or real resident records in git.

### Owners and acceptance evidence

| Owner | Owns | Deliverables and evidence |
|---|---|---|
| **Codex Pro** | Deterministic coordinator and event lifecycle | Keep both planners inside hard policy: preference-sensitive proposal selection, privacy, counters, venue re-planning, follow-up opt-in, quorum, and deterministic timeout fallbacks. Demonstrate no model can act or bypass database publication gates. |
| **Codex Plus** | Integration lead and delivery evidence | Reconcile the resident app, Supabase database, module contract and app UI; keep the acceptance report/master plan accurate; run lint, typecheck, app/module suites and relevant smoke checks on one commit; prepare the reviewable PR and Mac demo. |
| **Claude Pro** | Deep Agents/Bedrock behavior | Improve the proposal and counter assistance using only allowlisted aggregate choices; keep tool, subagent, filesystem and action access disabled; enforce Bedrock request tags and safe text/fallback behavior. Verify the live model only with synthetic inputs. |
| **OpenCode** | Supabase data layer and E2B evaluation | Review scoped Supabase access, migrations/RLS and recipient projections; keep E2B synthetic-only/offline/bounded; maintain poisoned-input and output validation. Preserve offline tests with no credentials. |
| **Cursor** | Expo resident experience | Show proposal rationale, verified public venue details, counter preview/copy and explicit resident action in a clear mobile/web flow. Preserve text fallback and stale-version refresh behavior. |
| **OTHER** | Pilot inputs and operational access | Review real boundary/venue/building data, pilot consent and venue records; configure deployment, worker schedule, test-account auth, backup and physical-device push. Test accounts may use the current password mode or Supabase team sender; custom SMTP is only a prerequisite for external resident email delivery. Never put secrets in git. |

### Execution order

1. **Baseline and scope:** Codex Plus records current branch/base SHA, merged PR #8 and current deployment; the six owners review the approved spec and shared contract. Confirm all code stays inside this repo's Borough Buddy folder.
2. **Core contract:** Codex Pro finishes negotiation, quorum, stale-version handling, deadlines and re-plans. Cursor reviews the card fields. Codex Plus confirms function and event payloads against `SHARED.md`.
3. **Safety and sponsors:** Claude Pro and OpenCode finish Deep Agent/Bedrock and Supabase/E2B integration against agreed allowlists. No sponsor feature or credential may be required to run unit tests.
4. **Real venue catalog:** OTHER verifies each candidate and source. Until this is complete, matching must produce no real recommendation and the demo must use a clearly labeled synthetic fixture. No false “verified” claims.
5. **Adversarial acceptance:** Codex Plus runs all checks on one commit. Cover at least 50 hand-rated re-plans and ten poisoned cases for the shared 60-case suite. Review explanation privacy and every member's approval status.
6. **Host integration:** Cursor connects the module to the owner's existing app/card/event bus if available. If that host is absent, document the exact API boundary and mark the full card demo unverified. Do not invent a substitute production interface.
7. **Commit and push:** Codex Plus reviews the diff for scope/secrets, makes focused commits and pushes to an appropriate reviewed PR against `main`. PR #8 is closed/merged; do not amend it. In this repository, branch-creation rules blocked a new branch, so the scoped resident assistance commit was added to the existing open Borough Buddy PR #10. A maintainer still owns merge approval.

## 5. Acceptance matrix

| Area | Pass condition | Evidence/status |
|---|---|---|
| Matcher | Exact weighted score, deterministic ties, 4-6 group, hard constraints and privacy | Unit tests + existing `matching.py` tests |
| Sparse cohort | Fewer than 15 produces no group; only configured four-builder demo exception | Unit test and explicit log |
| Quorum | Four approvals of current version confirm; stale version cannot approve; decline/timeout cannot be treated as acceptance | Unit tests + replay |
| Counters | Counter fields limited to time/eligible venue; values stay inside shared bounds; each counter creates a new version; max three rounds | Adversarial tests |
| Re-plan | Authenticated host event only; report has verification reference; another eligible venue is selected; prior approvals cleared | Host-event tests and replay |
| Group status | Card exposes `waiting`, `countering`, `accepted` or `declined` only; no private match score/reason | Snapshot tests |
| Building consent | Join and withdraw are idempotent; return only pseudonyms/count | Unit tests |
| Venue data | 15-25 verified, free, public places with sources and current review fields; unknowns are rejected | 16 candidates loaded; human review still blocked |
| Supabase | Scoped schema/storage and recipient-only projections with no secrets in clients | Hosted project/migrations applied; synthetic runtime/RLS checks passed |
| Deep Agents/Bedrock | Counter assistant uses only allowlisted shared facts, no tools/actions, Bedrock tag, timeout fallback | Local synthetic Bedrock smoke returned Deep Agent copy; `cb80591` and mounted-secret support `b6ad9ab` are in PR #10; hosted deploy/authenticated smoke still pending |
| Cross-group event | Mix residents from past groups, avoid overlapping commitments, and create a stable event only after current-cohort quorum | Resident Postgres migration `0022`; full synthetic API/database acceptance verifies residents from two past groups and quorum confirmation; hosted deploy remains pending |
| E2B | Synthetic input only, no internet/key, bounded run, validated result, sandbox killed | 73 module tests pass; credentialed 40-resident smoke previously succeeded |
| Resident host | Render resident web/API health, deployed UI, recurring worker and DB connectivity | Render web/API health was verified; recurring worker schedule remains unconfigured |
| PR delivery | Checks and summary on branch; reviewer can inspect the diff | PR #8 merged; PR #10 is open and awaits maintainer review/merge. GitHub's existing check runs the Python suite only; a TypeScript server test/typecheck job has now been added. |

Required offline checks:

```bash
python3 -m unittest discover -s modules/borough-buddy -v
python3 scripts/check_modules.py
python3 scripts/test.py
git diff --check
```

Record command output and commit SHA. Offline tests do not prove venue truth, AWS access, E2B access, pricing configuration, host integration, or a deployed demo.

## 6. Gaps that remain outside this code PR

**Hackathon module:** curator-reviewed venues; shared app/card host demo; human ratings for 50 re-plans; owner review/merge of new code. The prior 40-resident E2B and Bedrock runs have been performed with synthetic input.

**Resident pilot app:** real reviewed East Village boundary, approved building/facility records, reviewed venues, a hosted recurring worker, production backup/restore and support contact, EAS project/build credentials, physical-device push, and the pilot owner's go/no-go. Team-only authentication can use test accounts without custom SMTP; custom SMTP is only needed for external pilot residents. Keep planning disabled until the owner signs off.

## 7. Handoff format

At completion report: branch and commit SHA; PR link; changed files; checks and exact results; local/hosted demo status; whether any real venue was reviewed; Bedrock/E2B evidence; worker/host status; remaining OTHER/maintainer actions; privacy/safety choices. PR #8 is already merged. Never call the full pilot operational while its external data, worker, device and owner gates are open.

## Source documents checked

- *Blueprint Group 6* (Google Doc): project proposal, work split, timeline and six-person plan tabs.
- *Blueprint Group 6.pdf* and *Blueprint Group 6-2.pdf*: original requirements and task prompts. Treat as product history where current repo rules differ.
- `Alred-79/nyc-module-kit/specs/borough-buddy.md` and `plan/SHARED.md`: approved hackathon scope and fixed shared interface.
- Production Borough Buddy `AGENTS.md`: current app architecture and pilot constraints.
