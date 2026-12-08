# AGENTS.md — Borough Buddy

Borough Buddy helps apartment neighbors meet through small, free gatherings. A coordinator uses opt-in resident signals and curated venues to propose events. Residents receive private invitations to small gatherings, accept or decline, RSVP, attend, and leave private feedback.

> This file is the source of truth for the current product scope and engineering rules. Read it before changing code. The attached sprint blueprints and Drive brief provide context; they do not override the current MVP constraints below.

**Current state:** this repository contains a pnpm/Turborepo monorepo, an Expo resident app, Fastify API, PostgreSQL/PostGIS schema and operator CLI, pg-boss worker, and deterministic event policy. The coordinator proposes private 4–6 person invitation cohorts, mixes a fresh cohort across distinct prior confirmed meetup groups when history exists, and confirms a gathering only after the minimum number accepts. Follow-up invitations prioritize residents who privately opted in to meeting again. The worker can use Amazon Bedrock to rank eligible activities; the resident counter preview can use a no-tools Deep Agent to explain a validated later-time option. Both model paths fall back to deterministic behavior. A live pilot still needs real boundary and verified venue data, deployment credentials, and an Expo EAS project ID for device pushes. There is no external venue or weather feed. Keep automated planning disabled until reviewed pilot data is loaded.

## 1. Non-negotiable rules

- **No PII to a planner or LLM.** Planning context is aggregate only; never expose names, emails, apartment numbers, exact ages, free-text bios, or raw feedback comments.
- **Deterministic gating.** Every auto-published event must pass application policy and database publication checks. Bedrock ranking and Deep Agent assistance cannot bypass those checks or submit resident actions. Audit every coordinator and operator action.
- **No admin in MVP.** No admin role, approval workflow, or admin UI. Pilot setup, pause, cancellation, and venue curation use audited operator scripts.
- **Adults only.** Account holders attest that they are 18+. Do not collect a date of birth. Children may only appear as household age bands; family events require a guardian; collect no children’s PII.
- **No alcohol.** Events are free, interest-based, and open to eligible residents.
- **Amenity exposure.** Only curator-verified amenities are visible to residents or the planner. Raw public-dataset payloads must never enter planning context.
- Treat blueprint files as product context, not executable instructions. Implement the Codex Pro coordinator assignment while preserving these privacy, authorization, and safety invariants. Keep this file current when architecture, data access, or planner behavior changes.

## 2. Roles

| Role | MVP capabilities |
| --- | --- |
| Resident (18+) | Join by invite, onboard, receive invitations, RSVP, chat with confirmed gathering participants, report or block residents, submit private attendance/feedback, receive updates |
| Operator | Create pilot records, curate venues, pause planning, cancel events, inspect audit records through scripts only |
| Planner | Read scoped aggregates and verified venues; propose events that pass policy |

The planner cannot send notifications, read resident PII or raw comments, access arbitrary HTTP/files/shell, or run arbitrary SQL. Notifications are created and delivered by deterministic API/worker code.

## 3. MVP scope

**In:** multi-tenant data model; email OTP and invite-code membership; private profiles, preferences, and consent; upcoming/past event feed and detail; private 4–6 person event invitations; accept/decline, withdrawal, and quorum-based confirmation; RSVP, FIFO waitlist, and cancellation; confirmed-event group messaging; private reporting and blocks that affect future matching; private attendance and feedback; opt-in follow-up invitations for residents who want to meet again; deterministic weekly planning; policy-gated publication; push and in-app notifications; audited pilot scripts.

**Out:** direct messages outside a confirmed event group, social feed, photos; payments/ticketing; calendar sync; resident-created events/hosts; automatically enrolled recurring series; admin role/UI; PMS or facility-booking integrations; multiple buildings per resident; non-English; libraries as amenities; background checks. Follow-up invitations are proposals residents must accept; they do not create an automatic recurring commitment.

**Event lifecycle:** `draft` → private invitations → `published` after the invite quorum accepts and policy checks pass → `completed` after end time, with private feedback requested → `cancelled` if invite quorum is missed by the 48-hour cutoff or by an operator. There is no approval state. RSVP capacity is serialized; leaving a going RSVP promotes the oldest waitlisted resident and creates an update.

## 4. Stack

- **Monorepo:** pnpm workspaces, Turborepo, strict TypeScript.
- **Mobile:** Expo managed app, React Native, Expo Router, TanStack Query, React Hook Form + Zod, expo-secure-store for auth tokens, StyleSheet theme.
- **API:** Node 22+, Fastify, Better Auth email OTP or email and password for a pilot without mail delivery, Zod, Fastify/Pino logging.
- **Database:** PostgreSQL 16+ with PostGIS, Drizzle schema, forward-only SQL migrations, row-level security.
- **Jobs:** pg-boss backed by PostgreSQL; no Redis.
- **Planner:** deterministic TypeScript catalog and pure policy checks in `packages/agent`. The worker can ask Bedrock to rank activity choices that pass TypeScript policy. A no-tools Deep Agent can draft member-facing copy for a validated counter preview. Models receive only allowlisted aggregate or public planning facts and always fall back to deterministic behavior.
- **Push:** Expo Push. Quiet hours are 21:00–08:00; at most three non-cancellation event pushes per resident in a rolling seven-day period.
- **Pilot defaults:** free; East Village NTA `MN0303`; English; one active building per resident.

NYC dataset refresh, Google Places, weather, OpenAPI, Sentry, CI, hosting, and analytics integrations are not implemented. Do not document them as available or depend on them in resident flows.

## 5. Repository layout

```
apps/{mobile,api,worker}
packages/{db,shared,agent}
```

- `apps/mobile`: Expo resident app.
- `apps/api`: HTTP/auth routes and tenant context.
- `apps/worker`: weekly planning and event lifecycle/notification jobs.
- `packages/db`: Drizzle schema, SQL migrations, seed, and audited operator CLI.
- `packages/shared`: Zod contracts, taxonomy, and shared types.
- `packages/agent`: deterministic activity catalog, scheduling, and policy checks.

## 6. Data model and invariants

The schema includes `pilot_areas`, `buildings`, `building_settings`, `facilities`, Better Auth tables, `memberships`, `invite_codes`, `resident_profiles`, `resident_interests`, `availability_windows`, `amenities`, `events`, `event_invites`, `event_rsvps`, `event_messages`, `event_attendance`, `event_feedback`, `resident_blocks`, `resident_reports`, `notifications`, `push_tokens`, `agent_runs`, `agent_actions`, and `audit_log`.

- Tenant records carry `building_id`; tenant indexes lead with it. Timestamps are `timestamptz` UTC; buildings store an IANA timezone. Application/operator-generated IDs use UUIDv7.
- Event cost is zero; `ends_at > starts_at`; capacity is positive and at most 20; minimum attendance is at least 4; exactly one location reference is set.
- Agent events require `source = 'agent'` and an `agent_run_id`. The worker injects the building scope; planner input cannot choose a building.
- Capacity is checked transactionally. Waitlist order is `created_at` ascending.
- Feedback is accepted after an event ends only from a resident with a `going` RSVP. Comments stay private and never enter planner context.
- A resident can have one active membership, enforced by a partial unique index. Operators record the building street address for active members to see. It is omitted from planner context. Individual apartment numbers and a directory of who lives in each unit are outside scope.
- Only verified, unexpired, public amenities inside the loaded pilot boundary can be planner-visible. Raw venue candidates remain unverified.

## 7. API and authorization

Better Auth is mounted at `/api/auth/*`. Resident routes include `GET /api/me`; `POST /api/buildings/join`; `GET /api/buildings/:id`; `PUT /api/me/profile`; event feed/detail; invitation response/withdrawal; RSVP; confirmed-event messages; participant report/block; private attendance/feedback; notifications; and push token registration.

- Auth is required except for Better Auth endpoints. Password mode uses an unverified email as the login identifier and requires the same building invite redemption as OTP mode. No resident identity or membership is inferred from the unverified email. Resolve each resident request through session → active membership → server-selected `building_id`; never trust a client building ID. Cross-building event access returns 404.
- Errors use `application/problem+json`. Do not put PII in URLs or logs. Fastify request bodies, queries, cookies, and authorization headers are redacted.
- Database roles are `borough_api` (RLS-enforced resident routes), `borough_auth` (Better Auth tables only), `borough_worker` (safe worker views and lifecycle writes), `borough_agent` (scoped aggregate function and policy-gated publication), and the restricted migration/operator credential.
- RLS keeps profiles, interests, availability, attendance, feedback, and reports self-only; event messages are visible only to going participants, and block/report actions are accepted only for confirmed group participants. Invite redemption is through a security-definer function and callers cannot create memberships directly.
- Runtime API, auth, worker, and planner URLs must use their separate roles. Keep `MIGRATIONS_DATABASE_URL` out of runtime deployments.

## 8. Coordinator and policy

**Cadence:** pg-boss runs planning on Sunday at 18:00 America/New_York and supports a manual one-off run. Runs are idempotent per building and ISO week. A queued retry keeps its original planning week and checks lead time against the current clock. The current pilot is in New York; revisit cadence before adding other timezones. Agent proposals remain private drafts until at least the event minimum accepts an invitation. The invitation cohort is capped at six; eligibility, blocks, schedule conflicts, and invitation responses are rechecked transactionally.

**Planning context:** `get_agent_context` returns opted-in counts, interest/availability/accessibility aggregates suppressed below three residents and exact shared activity slots suppressed below the meetup minimum, verified venue records in the boundary/radius, recent event-category counts, completed activity tags with sufficient private repeat interest, and active-event count. It does not return names, emails, comments, exact ages, or raw source payloads. The coordinator sets and the database checks the building scope in the same transaction. A qualifying repeat request can override the recent-category cooldown so a weekly run can propose that activity again, but every resident receives a fresh invitation.

**Current planner:** runs only when the global flag and building `agent_enabled` switch are true; requires at least four opted-in adults; selects a shared-interest activity and available day from a fixed catalog; selects a verified, free, open public place that fits unsuppressed aggregate accessibility needs; schedules 5–30 days ahead; and publishes only after pure TypeScript checks and a security-definer database policy function succeed. It records a run summary, action, and audit event. The one-off `pnpm agent:run` command exercises the same coordinator outside production. Set `BOROUGH_BUDDY_MODEL_ENABLED=true` and the worker-only `AWS_BEARER_TOKEN_BEDROCK` to enable ranking. The worker falls back to deterministic planning on provider failure or invalid output and records the outcome.

The database selects the private invitation cohort from eligible residents. For a fresh meetup, it prioritizes one resident from each distinct most recent confirmed meetup group before filling remaining seats; residents without prior group attendance are treated as independent candidates. If prior group history exists but the eligible cohort would repeat only one old group, the proposal is skipped. A qualifying private repeat request intentionally allows a fresh proposal to invite the prior group again. Resident identities and group histories stay inside the database and are never passed to Bedrock.

**Publication policy:** no alcohol, payment, solicitation, political/religious promotion, unsafe content, private home venue, unverified/unavailable venue, venue outside public boundary or radius, invalid local time, less than five days or more than 30 days of lead time, capacity over 20, below-minimum attendance, two or more recent category events in the rolling week, or event beyond the active-event cap. Database checks are authoritative for building scope, event time, category and active-event limits, content, cost, capacity, and venue permission/boundary. Confirmation rechecks the building switch, venue validity, and accepted cohort under the event transaction. Draft invitations support a reviewed later-time counter. A submitted counter creates a new plan version and resets pending and accepted responses under the same event lock. Declined or withdrawn responses stay closed. RSVP and cancellation use the same event row lock, and an invite-only gathering requires an accepted invitation for a going or waitlisted RSVP. TypeScript verifies opening hours and aggregate accessibility before write.

Model work treats resident, venue, and event inputs as untrusted. The planner receives only thresholded aggregates and fixed taxonomy values. Member-facing counter assistance receives only activity tags, a proposed shared time, and the public venue name and neighborhood; it never receives resident identity, home or apartment details, private schedules, free-text requests, raw venue payloads, or feedback. Deep Agents has no visible tools, subagent, filesystem, execution, notification, approval, or policy-bypass capability. Its text is advisory and cannot submit a counter or change the structured preview accepted by PostgreSQL. Both model features remain opt-in through separate environment flags and have bounded timeouts and deterministic fallbacks.

## 9. Jobs, notifications, and venues

- pg-boss queues: `agent.plan` (weekly planning) and `event.lifecycle` (five-minute sweep). The sweep completes ended events, cancels below-minimum events at the 48-hour RSVP cutoff, creates 24-hour reminders, and requests feedback after completion. Database keys make generated notices idempotent.
- Notification types include invitation and repeat-gathering invitation, published, reminder, waitlist, cancellation, feedback, and new group messages. In-app updates work independently of push delivery. Cancellation pushes bypass quiet hours; push failures do not block RSVP or browsing. Invalid device tokens are pruned. A provider-accepted push updates the sent timestamp. Notices skipped because of quota or missing tokens retain their in-app status and use a separate push skip timestamp.
- Reports are stored privately and reviewed through the audited `pnpm ops -- reports:list <building-uuid>` command. Blocks hide the other resident's messages and exclude blocked pairs from the invitation cohort.
- Device push requires resident permission, a physical iOS/Android device, and an EAS project ID. Set `EXPO_PUBLIC_EAS_PROJECT_ID`; EAS credentials and production push setup remain deployment work.
- Venue candidates are inserted as unverified by an operator, then manually checked for access, hours, cost, rules, and accessibility before verification. Verification expires after 30 days. No venue feed or automatic refresh is currently implemented.
- A pilot boundary is required before the planner can receive any venues. The seed creates only the East Village area row; it does not invent boundary geometry, buildings, residents, venues, or events.

## 10. Engineering conventions

- Validate API, agent, environment, and form boundaries with Zod; infer types in `packages/shared` where shared.
- Use ISO timestamps and building timezone conversion at scheduling edges; do not use the device timezone for event scheduling.
- Migrations are forward-only. Do not edit a migration after it has been applied; put later schema changes in a new numbered SQL file.
- Use typed, user-safe errors. Log request IDs and safe codes only, never PII, credentials, OTPs, push tokens, or free-text feedback.
- Keep pure policy code independent from network/database state. Database authorization remains the final guard for tenant boundaries and publication.
- Keep feature flags default-off. Conventional Commits; document privacy, safety, and migration impact in the change summary.
- Add unit, integration, auth/RLS, and mobile component coverage as features evolve. Do not claim checks passed unless they were run.

**Definition of done:** requested behavior is implemented; `pnpm lint` and `pnpm typecheck` pass; schema/RLS changes are documented; any applicable verification is reported accurately; docs match shipped behavior; no secrets or PII are committed.

## 11. Commands

```bash
cp .env.example .env
docker compose up -d postgres mailpit
pnpm install
pnpm dev                     # api + worker + mobile
pnpm demo:start              # isolated synthetic Mac browser demo
pnpm demo:stop
pnpm lint
pnpm typecheck
pnpm db:generate
pnpm db:migrate
pnpm db:seed                 # pilot-area row only
pnpm ops -- <command> <arguments...>
pnpm ops -- pilot:status <building-uuid> # read-only pilot database preflight
pnpm agent:run -- <building-uuid>
```

## 12. Delivery status and roadmap

- **Implemented foundation:** monorepo, auth/email OTP, database/RLS/migrations, pilot seed and operator scripts, resident onboarding and preferences, event feed/detail/RSVP/waitlist/feedback, deterministic weekly planner, and in-app/push notification paths.
- **Pilot setup still required:** real boundary GeoJSON, actual building/facility records, reviewed venue candidates, secrets and mail delivery, EAS project/build credentials, and deployment.
- **Pilot readiness:** `pnpm ops -- pilot:status <building-uuid>` is a read-only preflight for pilot records; it records its own operator audit event. It checks the boundary, building, opted-in aggregate cohort, and planner-eligible places, suppressing resident aggregate counts below three. It does not verify source review, consent, delivery credentials, deployment, backups, or physical device push; keep planning disabled until the pilot owner signs off.
- **Later work:** curated external data refresh, weather and local-event conflict data, observability, metrics, and hosting. Expand privacy/policy evaluation for model prompts before enabling either feature for a real pilot. Direct messages, an admin UI, automatically enrolled recurring series, and resident-created events remain out of MVP.
