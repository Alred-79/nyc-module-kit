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

The forward-only venue-replanning migration was applied to the hosted Supabase project. In an isolated synthetic building, a previously confirmed event's venue was marked unavailable and replaced with a second synthetic verified public venue. The scoped worker function produced a new draft version, reissued invitations to four still-eligible residents, and cleared stale RSVPs. This exercised database policy and state changes only; the coordinator worker and resident UI changes still need deployment before the hosted app automatically performs or displays this flow.

## Pilot readiness preflight

The `pnpm ops -- pilot:status <building-uuid>` command was smoke-checked against the isolated synthetic acceptance building. It checked pilot records without changing pilot settings, recorded an operator audit entry, and reported the test boundary, cohort, venue, and availability prerequisites as ready while both coordinator switches remained off. This result applies only to synthetic fixtures. The command does not certify source review, building authorization, resident consent, deployment secrets, production email, backups, or physical-device push.

## Migration and release notes

Migrations 0011 through 0016 add push skip tracking, serialize RSVP changes, recheck policy at confirmation, revoke the planner's base-table reads, audit skipped plans, and require an accepted invitation for an invite-only RSVP. Existing push timestamps are retained. Any skipped notices recorded as sent by the old implementation age out of the seven-day quota window.

Use PR #1's checks for CI against the current branch head. The passing local database and browser checks use synthetic fixtures. Person 3 owns approved pilot data, production email and deployment credentials, and physical device/EAS verification. Keep live pilot planning disabled until those checks pass.
