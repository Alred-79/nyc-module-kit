# Borough Buddy Server

REST API backend for the Borough Buddy Expo app in [`../mobile`](../mobile). It implements the
endpoints the mobile app calls at `EXPO_PUBLIC_API_URL`, backed by a Prisma database (SQLite
locally, Postgres when hosted). To host it on Render, see [`../DEPLOY.md`](../DEPLOY.md).

Authentication is **mocked** for now: no email is sent, any one-time code verifies, and sessions
are opaque bearer tokens stored in the database. This is intentionally not production auth.

## Stack

- **Express 5** + TypeScript (run with `tsx`)
- **Prisma 6** ORM with **SQLite** (zero-config local file DB)
- **Zod** request/response validation, sharing the mobile app's contract shapes
- `cors`, `dotenv`, `date-fns` / `date-fns-tz` (New York time math)

> Prisma is pinned to `6.x` because Prisma 7 moved datasource URLs out of `schema.prisma` into a
> driver-adapter setup. Upgrade deliberately if you want 7+.

## Quick start

```bash
pnpm install
pnpm db:push      # create prisma/dev.db from the schema
pnpm db:seed      # insert demo residents, venues, groups, meetups
pnpm dev          # http://localhost:8000 (watch mode)
```

`pnpm start` runs once without watch. Health check: `GET /health` → `{"status":"ok"}`.

## Scripts

| Script            | What it does                                             |
| ----------------- | -------------------------------------------------------- |
| `pnpm dev`        | Run with hot reload on `PORT` (default `8000`).          |
| `pnpm start`      | Run the server once.                                     |
| `pnpm build`      | Compile to `dist/` with `tsc`.                           |
| `pnpm typecheck`  | `tsc --noEmit`.                                          |
| `pnpm db:push`    | Sync the SQLite schema (no migration history).           |
| `pnpm db:seed`    | Reset demo data and re-seed.                             |
| `pnpm db:reset`   | Force-reset the database, then seed.                     |
| `pnpm db:studio`  | Open Prisma Studio.                                      |

## Environment

Copy `.env.example` to `.env` (never commit `.env`; it is git-ignored):

```
DATABASE_URL="file:./dev.db"
PORT=8000
# Planner model, optional. AWS Bedrock is used when a model id and AWS credentials are set:
BOROUGH_BUDDY_BEDROCK_MODEL=""   # e.g. us.amazon.nova-lite-v1:0
AWS_BEARER_TOKEN_BEDROCK=""      # or AWS_ACCESS_KEY_ID/AWS_SECRET_ACCESS_KEY, or AWS_PROFILE
AWS_REGION="us-east-2"
# Otherwise OpenRouter:
OPENROUTER_API_KEY=""
OPENROUTER_MODEL="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
```

`DATABASE_URL` is resolved relative to `prisma/`, so the database lives at `prisma/dev.db`.
The planner agents (Deep Agents) use **AWS Bedrock** when `BOROUGH_BUDDY_BEDROCK_MODEL` and AWS
credentials are set; every Bedrock call carries `requestMetadata.module=borough-buddy`. Otherwise
they use OpenRouter (`OPENROUTER_API_KEY`, any tool-calling `OPENROUTER_MODEL`). With neither,
`POST /getEventRecommendations` returns `503`, and `POST /groups/form` with `agent: true` falls
back to the matcher's choice and the rule-based planner.

To use Postgres instead: change `provider` in `prisma/schema.prisma` to `postgresql`, point
`DATABASE_URL` at your server, and run `pnpm db:push` again. User interests, event tags, and place
tags are normalized into an `Interest` table with many-to-many joins (a Meetup is the product's
"Event"; places are candidate venue locations for the planning agent).
The remaining JSON columns (`availability`, `icebreakers`, blocked user ids) are stored as strings
because SQLite has no array type; they work unchanged on Postgres.

## Authentication (mock)

The mobile app's remote auth adapter talks to `/api/auth/*` when Supabase is not configured. This
server implements those Better Auth-shaped endpoints:

| Method & path                                    | Behavior                                          |
| ------------------------------------------------ | ------------------------------------------------- |
| `POST /api/auth/email-otp/send-verification-otp` | Validates the email; sends nothing.               |
| `POST /api/auth/sign-in/email-otp`               | Accepts any non-empty `otp`; creates the user if new, returns `{ token, user }`. |
| `GET  /api/auth/get-session`                     | `Authorization: Bearer <token>` → `{ user }`, or `401`. |
| `POST /api/auth/sign-out`                        | Deletes the session token.                        |

All data endpoints require `Authorization: Bearer <token>`.

## Data API

Mirrors `BoroughBuddyApi` / `src/api/remoteClient.ts` in the mobile app.

| Method & path                     | Purpose                                             |
| --------------------------------- | --------------------------------------------------- |
| `GET  /me`                        | Current user's profile.                             |
| `PUT  /me/profile`                | Partial profile update (onboarding rules enforced). |
| `GET  /me/home`                   | Home feed: invitations, upcoming meetups, follow-ups. |
| `GET  /me/groups`                 | Viewer's groups with public member summaries.       |
| `POST /me/safety-actions`         | Block / report / account-deletion requests.         |
| `GET  /meetups/:id`               | Meetup detail (members only).                       |
| `POST /meetups/:id/rsvp`          | `{ "decision": "accepted" \| "declined" }`; confirms at 3 accepts. |
| `GET  /venues/:id`                | Public venue summary (backed by `Place`; legacy `Venue` fallback). |
| `POST /getEventRecommendations`   | `{ "groupId": "..." }` → plans and saves a Meetup (`201`). |

Errors are RFC 7807-style `{ title, detail }` with status `400/401/404/409/422/500/502/503`,
matching the mobile client's status → error-code mapping.

## Event recommendation agent

`POST /getEventRecommendations` is mounted behind auth. Send `{ "groupId": "grp_..." }`; the caller
must be a member of the group. The route loads the group's members, interest tags, and availability,
then runs a Deep Agents planner (via OpenRouter) with the `searchPlaces` tool:

- `src/agent/tools.ts` — `searchPlaces` takes an interest **ID** (e.g. `{ "interest": "board_games" }`)
  and returns matching places with their addresses, descriptions, and interest tags.
- `src/agent/recommendation.ts` — Zod schema for the structured `Meetup` the agent must return.
- `src/agent/planner.ts` — system prompt, group context, and `createDeepAgent` invocation.
- `src/agent/model.ts` — OpenRouter `ChatOpenAI` factory (`OPENROUTER_API_KEY`, `OPENROUTER_MODEL`).

The chosen `venueId` must be a seeded `Place`; the saved Meetup copies that Place's interest tags.
Returns the same `MeetupProposal` shape as the home feed (`201`), `503` when no API key is set, and
`502` if the planner output cannot be persisted.

## Point the mobile app at this server

In `../mobile/.env`:

```
EXPO_PUBLIC_API_URL=http://localhost:8000
```

Leave `EXPO_PUBLIC_SUPABASE_*` unset so the app uses the mock-auth endpoints above. Then start the
app and sign in with any email; the demo residents are seeded under
`<name>@demo.boroughbuddy.test` (e.g. `maya@demo.boroughbuddy.test`).

On a physical device, `localhost` points at the phone — use your machine's LAN IP
(e.g. `http://192.168.1.20:8000`) or a tunnel instead.

## Layout

```
server/
  prisma/
    schema.prisma        # models: User, Session, Venue (legacy), Group, GroupMember,
                         #         Meetup (= Event, references Place), Rsvp, SafetyAction,
                         #         Interest (M2M with User, Meetup, Place), Place
    seed.ts              # demo data (mirrors mobile/src/api/mockData.ts)
  src/
    index.ts             # bootstrap + listen
    app.ts               # express app + route wiring + CORS/JSON
    auth.ts              # bearer token → session → user middleware
    contracts.ts         # Zod schemas shared with the mobile app
    projections.ts       # DB records → public API shapes
    dates.ts             # America/New_York helpers
    db.ts                # PrismaClient singleton
    errors.ts            # HttpError + error middleware
    json.ts, ids.ts, constants.ts
    agent/               # model.ts, planner.ts, recommendation.ts, tools.ts
    routes/              # auth.ts, me.ts, meetups.ts, venues.ts, recommendations.ts
```

## Notes / next steps

- Real auth (Supabase or Better Auth) replaces the `/api/auth/*` handlers and the session table.
- Passwords/refresh tokens, rate limiting, and email delivery are intentionally out of scope.
- Add migrations (`prisma migrate dev`) before treating this beyond a local prototype.

## Group matching

`src/matching/` is the TypeScript port of the Python matcher (`../matching.py`,
`../onboarding.py`): weights proximity 35, interests 25, availability 25, social 10,
budget 5; groups of 4-6; hard rules (adult attestation, finished onboarding + invite
consent, blocks both ways, shared slot, walking limit from the user's public area point,
same building when known, each member's group-size cap, accessibility needs as hard venue
requirements, 15-person minimum pool with a logged all-demo exemption) run before scoring.
Past groupmates may join a fresh mix, but an entire existing group is never recreated.

- `formNewGroups(prisma, { persist, allowDemoExemption })` loads users/groups/places and
  returns new groups; `planNewGroups(...)` is the pure version.
- `POST /groups/form` `{ "persist": false, "demo": false }` runs it. Responses show only a
  group the caller is in and include its id, shared tags/slots, candidate place ids and size.
  With `persist: true`, plan that event afterwards with
  `POST /getEventRecommendations { groupId }`.
- `POST /groups/form` `{ "agent": true }` runs the same matcher, then the agent may only
  choose, name and explain one of the rule-passing cohorts and draft its first meetup. If a
  model fails or none is configured, the matcher's top cohort and the rule-based planner
  (`src/agent/rulesPlanner.ts`) are used. The group is saved; the server log says who decided.
- Demo data: `pnpm db:seed && pnpm db:seed:neighbours` adds 10 made-up neighbours with no
  groups, so the pool reaches 15 and a fresh group forms with Maya.
- The model receives only group size, shared interest tags and shared day-parts. The server
  attaches event/group IDs and lifecycle state after validating the model response.
- `pnpm test` runs the tests, including a parity check against `matching.py` output.
