# Borough Buddy acceptance report

## Local engineering verification

The native Mac demo was started against a dedicated PostgreSQL 16/PostGIS database and Mailpit, stopped, and restarted. A repeat run found and reused the same confirmed gathering and pending invitation. The browser flow rendered the welcome screen, submitted a real local email code, showed a confirmed event in the resident feed, and opened its venue details. A second browser account opened its actionable invitation. A new synthetic resident redeemed a single-use invite, completed onboarding, and reached the feed. The Docker launcher is configured separately; native startup is the Mac path exercised here.

The database acceptance run used synthetic accounts and the actual API and worker. It verified:

- Email OTP, a one-use invite under concurrent requests, onboarding, adult profile enforcement, and tenant isolation using two buildings.
- Planner role denial for direct resident, raw venue, and feedback reads and for direct publication. A scoped run created a private draft with six eligible invitees. Repeated calls in the same week produced no second proposal.
- Confirmation after four acceptances. Concurrent confirmation attempts produced one transition. A paused building or an expired venue blocked confirmation. Draft records are readable only by invited residents, who can inspect the verified public venue and accessibility before deciding.
- Final-seat contention, one FIFO waitlist promotion, and one promotion notice. Chat visibility and block behavior. Completion, private feedback, fresh repeat invitations, and low RSVP cancellation.
- Captured API logs excluded the fixture email, invite code, chat message, and private feedback.

The API tests verify that invited residents can review the verified venue in a draft and after confirmation. Planner and worker tests cover deterministic input ordering, venue and active-event gates, scoped aggregate validation, building-local ISO week and DST, and simulated push outcomes. The push checks distinguish provider acceptance, skipped delivery, invalid tokens, and transient failures.

## Hosted venue re-planning check (synthetic fixture)

The forward-only venue-replanning migration was applied to the hosted Supabase project. In an isolated synthetic building, a previously confirmed event's venue was marked unavailable and replaced with a second synthetic verified public venue. The scoped worker function produced a new draft version, reissued invitations to four still-eligible residents, and cleared stale RSVPs. The resident API/UI and venue re-planning code is included in PR #8, which the maintainer merged on 2026-12-07. Render's resident web service reported the corresponding deployment live and `/health` returned `ok`. A recurring hosted worker schedule has not been configured, so automatic venue checks and weekly planning are not yet running in production.

## Agent assistance and sponsor tools

The worker's optional Bedrock activity ranking uses only prevalidated activity choices and falls back to the deterministic planner. The separate Borough Buddy module has a Deep Agents/Bedrock copy writer and a bounded E2B synthetic-neighborhood run; its verified E2B run used 40 generated residents, and its model call used the `borough-buddy` request tag with no tools. The resident counter-preview path uses an opt-in no-tools Deep Agent for a short explanation of a database-validated later time. It receives only activity tags, the proposed shared time, and public venue name/neighborhood; it cannot submit the counter, and timeouts return fixed text. A local credentialed Bedrock/Deep Agents smoke using fictional facts returned member-facing copy with the Bedrock request tag. The original feature is commit `cb80591`; the API's mounted-secret fallback is `b6ad9ab`. Both are in open PR #10. Render still needs a fresh deploy and a hosted authenticated smoke.

The hosted resident workflow now mixes fresh invitation cohorts across residents' most recent confirmed meetup groups. Forward-only migration `0022_cross_group_invitation_cohorts.sql` makes the database select one eligible attendee from each distinct prior group before filling remaining seats. If historical groups exist but all eligible invitees belong to only one of them, the coordinator records a skip instead of rebuilding that group. A qualifying private repeat request still creates a fresh proposal for that group. Group history remains inside PostgreSQL and is not sent to Bedrock. The full synthetic resident acceptance flow passed with two prior groups, a mixed private invitation cohort, a one-group-only deferral, quorum confirmation, and an opt-in repeat. The Python replay and the separate Express/Prisma/SQLite server remain standalone prototypes; the hosted resident app uses the Fastify API and Supabase PostgreSQL/PostGIS via Drizzle.

## Pilot readiness preflight

The `pnpm ops -- pilot:status <building-uuid>` command was smoke-checked against the isolated synthetic acceptance building. It checked pilot records without changing pilot settings, recorded an operator audit entry, and reported the test boundary, cohort, venue, and availability prerequisites as ready while both coordinator switches remained off. This result applies only to synthetic fixtures. The command does not certify source review, building authorization, resident consent, deployment secrets, production email, backups, or physical-device push.

## Open pilot and integration items

- The Supabase project and migrations are present, but the 16 seeded venue candidates remain unverified. A human curator must confirm source, hours, public/free access, rules, location and accessibility before they can be recommended.
- The real East Village boundary, authorized building/facility records, resident opt-in/invite path, and pilot-owner go/no-go are not loaded or approved. Automated planning must remain disabled.
- The resident web/API service is hosted on Render, but no hosted pg-boss worker schedule, production backup/restore evidence, or pilot support contact has been recorded.
- Cross-group cohort selection is implemented and covered by local full-stack acceptance, but migration `0022` and the resident changes still need maintainer merge and a fresh Render deployment/authenticated smoke before claiming the hosted app has this behavior. The legacy static/Express demo uses mock mode and is not the hosted resident service.
- Team-only resident-app testing can use Better Auth password mode with email verification disabled or the local Mailpit OTP flow. Supabase module test accounts can use the default organization sender, subject to its two-message-per-hour limit. Custom SMTP is only required before sending pilot sign-in email to external residents. Physical-device push still needs an EAS project/build configuration and device verification.
- The current model code has deterministic fallback. The Deep Agent UI/API feature is pushed to PR #10; its Render deploy, API Bedrock credential/feature-flag configuration, and hosted authenticated smoke remain open. Model prompt privacy/policy evaluation is still needed before real-pilot enablement.
- The 50-case replanning CSV is synthetic and has not been completed by human reviewers; do not describe it as a human-rated evaluation.

## Migration and release notes

Migrations 0011 through 0016 add push skip tracking, serialize RSVP changes, recheck policy at confirmation, revoke the planner's base-table reads, audit skipped plans, and require an accepted invitation for an invite-only RSVP. Existing push timestamps are retained. Any skipped notices recorded as sent by the old implementation age out of the seven-day quota window.

On 2026-12-07, the resident app's `pnpm lint`, `pnpm typecheck`, and `pnpm test` passed. The full local API/database acceptance run also passed after applying migration `0022`; it used only synthetic buildings, residents, and venues. One acceptance run exposed a PostgreSQL parameter type-inference error while generating feedback notifications; explicit UUID casts fixed it, and the acceptance run passed on retry. The Python module suite previously passed 117 tests, with two PostgreSQL persistence tests skipped because no disposable database was configured. `scripts/check_modules.py` found zero failing modules; its sponsor-field warning belongs to `agent-starter`, not Borough Buddy. PR #8 is merged; PR #10 still needs maintainer review/merge and a fresh hosted deployment/authenticated smoke. Keep live pilot planning disabled until pilot data and the separate operational readiness record are complete.
