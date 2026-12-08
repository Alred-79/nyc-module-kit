# Borough Buddy — mobile app

Expo (managed) + Expo Router app for the New Brunswick, NJ pilot: sign-up, one-question-per-screen
onboarding, Home with meetup invitations, meetup and venue details, Groups/Messages shells, and Profile with preferences,
privacy and safety controls. It runs standalone against a typed mock backend, and switches to a
real API with one env flag.

Plan, conflict log and handoff notes: [`PLAN.md`](./PLAN.md). Product and engineering rules:
[`../../AGENTS.md`](../../AGENTS.md) (where it conflicts with the hackathon spec, `PLAN.md`'s
Conflict Resolution Log wins).

## Setup

Requires Node 22 and pnpm.

```bash
# Terminal 1 — the REST API (see ../server/README.md)
cd modules/borough-buddy/server
pnpm install
pnpm db:push && pnpm db:seed
pnpm dev                     # http://localhost:8000

# Terminal 2 — the app
cd modules/borough-buddy/mobile
pnpm install
cp .env.example .env.local   # optional; defaults to the local API URL
pnpm start                   # Expo dev server (press w for web, or scan the QR code)
```

A fresh clone needs one `pnpm start` before `pnpm typecheck`: typed routes are generated into the
gitignored `.expo/` folder.

| Command                                  | What it does                                           |
| ---------------------------------------- | ------------------------------------------------------ |
| `pnpm start`                             | Expo dev server (`--clear` if an edit doesn't show up) |
| `pnpm web` / `pnpm ios` / `pnpm android` | Start and open a target                                |
| `pnpm typecheck`                         | `tsc --noEmit` (strict, `noUncheckedIndexedAccess`)    |
| `pnpm lint`                              | ESLint (`eslint-config-expo` + Prettier)               |
| `pnpm test`                              | Jest + React Native Testing Library                    |
| `pnpm format` / `pnpm format:check`      | Prettier                                               |

### Running on a phone with Expo Go

1. Install **Expo Go** from the App Store or Play Store. Its SDK must match the app's Expo SDK
   (`expo` in `package.json`).
2. Put the phone and computer on the same Wi-Fi network and run `pnpm start`.
3. Scan the QR code (iOS: Camera app; Android: Expo Go). If the network blocks LAN traffic, use
   `pnpm start --tunnel`.
4. The default API URL is `http://localhost:8000`. On a physical phone, set
   `EXPO_PUBLIC_API_URL` to your computer's LAN address (e.g. `http://192.168.1.20:8000`).

The app loads profiles, groups, meetups, venues, safety actions, and sessions from the Borough
Buddy REST API (`../server`, default `http://localhost:8000`). Start the API before the app. On
native the session token lives in `expo-secure-store`; on web it falls back to AsyncStorage. No
app data is persisted on the device.

## Environment flags

Only `EXPO_PUBLIC_*` values are bundled, so never put secrets in them. They're validated with Zod
in `src/config/env.ts`; the app refuses to start with an invalid combination.

| Flag                            | Default                 | Meaning                                                                                                                      |
| ------------------------------- | ----------------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| `EXPO_PUBLIC_API_URL`           | `http://localhost:8000` | Base URL of the Borough Buddy REST API.                                                                                      |
| `EXPO_PUBLIC_DEMO_EMPTY_NEARBY` | `false`                 | Test double only: force Home's "Not enough people nearby yet" state in the in-memory mock used by Jest. Not read at runtime. |

### Demo rehearsal (local API)

- **Sign-in screen:** enter one of the seeded demo emails (`maya@demo.boroughbuddy.test`,
  `devon@…`, `priya@…`, `lucas@…`, `hannah@…`, `kenji@…`) and any code — the local server's mock
  auth accepts any non-empty OTP. A new email signs up as a fresh neighbor.
- **Profile → Switch demo resident / Demo tools:** these were backed by the removed on-device mock,
  so they're hidden when running against the REST API. Use the sign-in screen to switch residents.
- **Resetting data:** run `pnpm db:reset` in `../server` to re-seed venues, groups, meetups, and
  demo residents. Meetup dates are seeded relative to the reset.

> The in-app mock (`src/api/mockClient.ts`, `src/api/mockDb.ts`) now exists only as a deterministic
> test double for Jest; screens never touch AsyncStorage for app data at runtime.

## Project layout

```
app/                     Expo Router routes only (file = URL)
  _layout.tsx            Providers + auth/onboarding guards (Stack.Protected)
  (auth)/sign-in.tsx     Email sign-in/up + demo residents
  (onboarding)/*.tsx     8 single-question steps: /identity … /consent
  (tabs)/                Home (/), Groups, Messages, Profile
  events/ venues/        Meetup details, invitation responses, and venue information
  messages/ feedback/ notifications.tsx   Teammate placeholders
src/
  api/                   contracts.ts, client.ts (interfaces + remote wiring), remoteClient.ts,
                         queries.ts (TanStack Query hooks), mockClient/mockData/mockDb (Jest-only)
  auth/                  AuthContext (useAuth, useApi), tokenStorage
  components/            UI primitives + MeetupCard, GroupCard (import from '@/components')
  onboarding/            steps.ts (step order + per-step Zod schemas), OnboardingContext, OnboardingFrame
  profile/               Profile sections: preferences, invitations, privacy summary, safety controls
  dev/                   Mock-only DemoToolsPanel and DemoAccountSwitcher
  navigation/routes.ts   Href builders for every route
  theme/tokens.ts        Colors, spacing, radii, type scale
  utils/                 dates.ts (America/New_York), logger.ts (PII-redacting)
  testing/renderApp.tsx  Test helper: renders the real app/ routes with the mock backend
  __tests__/             Jest suites
```

Conventions: screens use `Screen` + primitives + theme tokens (no hex values), data comes only from
the hooks in `src/api/queries.ts` (never import `mockClient`/`remoteClient` in a screen), forms use
React Hook Form + `zodResolver`, dates go through `src/utils/dates.ts`, and logging goes through
`logger` (never PII).

## Temporary contracts (move to `packages/contracts`)

`src/api/contracts.ts` holds the mobile app's proposal for the shared API contract. Every schema is
marked `TEMPORARY` and should move to `packages/contracts` once the monorepo workspace exists, so
the API (Member 2) and the app share one source of truth.

| Schema                                           | Notes                                                                                                                                                                                                                                                                                                                        |
| ------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `UserProfileSchema` / `UpdateProfileInputSchema` | Self only, never returned for other users. Completed profiles require name, 22–35 confirmation, area, ≥2 interests and ≥1 free time. `meetupInviteConsent` can be turned off after onboarding (invitations paused); the backend must reject the update that first sets `onboardingCompleted: true` unless consent is `true`. |
| `PublicMemberSummarySchema`                      | What group members see: `id`, `firstName`, `sharedInterests`. Strict — any extra field fails.                                                                                                                                                                                                                                |
| `PublicVenueSummarySchema`                       | Public venue info only; no coordinates; venues are always free.                                                                                                                                                                                                                                                              |
| `MeetupProposalSchema`                           | `America/New_York` timezone, `confirmedCount` (a count, never names), `userRsvpStatus`, `isFollowUpOffer`. No cost fields.                                                                                                                                                                                                   |
| `GroupSummarySchema`                             | 4–6 members, first names + shared interests.                                                                                                                                                                                                                                                                                 |
| `HomeFeedResponseSchema`                         | `matchPoolStatus: 'ready' \| 'not_enough_nearby'` plus pending / upcoming / follow-up lists.                                                                                                                                                                                                                                 |
| `SafetyActionRequestSchema`                      | `block_user` · `report_issue` (category + details) · `request_account_deletion` (`confirm: true`). Response is only `{ status: 'received', referenceId }`.                                                                                                                                                                   |

REST paths live in `src/api/remoteClient.ts` (`/me`, `/me/profile`, `/me/home`, `/me/groups`,
`/meetups/:id`, `/meetups/:id/rsvp`, `/venues/:id`, `/me/safety-actions`, Better Auth email OTP
under `/api/auth/*`) and are implemented by `../server`.

## Teammate plug-in guide

Navigate with the builders in `src/navigation/routes.ts`, never hand-written paths, so a route can
be renamed in one place. Route params are opaque IDs from the contracts; never put PII in a URL.
Unfinished routes use `FeaturePlaceholder` and document their planned contracts in file-level comments.
Keep the route and params when implementing those screens.

| Owner                            | Route / file                                                        | Builder                                        | Params                                             | Data available                                                         | Rules                                                                                                                                                                                                                       |
| -------------------------------- | ------------------------------------------------------------------- | ---------------------------------------------- | -------------------------------------------------- | ---------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Member 2 — auth & account safety | `src/api/remoteClient.ts`, `src/auth/AuthContext.tsx`               | —                                              | —                                                  | `AuthAdapter` (email OTP, restore, sign out); `submitSafetyAction`     | Implement the `BoroughBuddyApi` endpoints. Profile already calls `useSubmitSafetyAction()` for block / report / deletion and shows the returned `referenceId`. A `401`/`403` on any query signs the user out automatically. |
| Member 3 — groups & matching     | `app/(tabs)/groups.tsx` (slot below the list)                       | `routes.groups`                                | —                                                  | `useGroups()` → `GroupSummary[]`; `useHomeFeed().data.matchPoolStatus` | Explain matches without showing anyone's area, age or schedule.                                                                                                                                                             |
| Member 4 — event details & RSVP  | `app/events/[id].tsx`                                               | `routes.event(id)`                             | `id: MeetupProposal['id']`                         | `useMeetup(id)`; `useRespondToMeetup()` (refreshes Home and Groups)    | RSVP only on an explicit tap; never accept on the user's behalf. Opened from MeetupCard's "View details".                                                                                                                   |
| Member 5 — venue details         | `app/venues/[id].tsx`                                               | `routes.venue(id)`                             | `id: PublicVenueSummary['id']`                     | `useVenue(id)`                                                         | Public venue info only; show "Free", never prices. Opened from MeetupCard's venue line.                                                                                                                                     |
| Member 6 — group chat            | `app/(tabs)/messages.tsx` (list slot), `app/messages/[groupId].tsx` | `routes.messages`, `routes.groupChat(groupId)` | `groupId: GroupSummary['id']`                      | `useGroups()` (`hasUnreadMessages`, first names)                       | Group chats only; no direct messages between strangers.                                                                                                                                                                     |
| Member 6 — feedback              | `app/feedback/[eventId].tsx`                                        | `routes.feedback(eventId)`                     | `eventId: MeetupProposal['id']` (completed meetup) | `useMeetup(eventId)`                                                   | Feedback is private: never shown to members or sent to an AI model. Entry point should be the feedback-request notification (mock: Profile → Demo tools).                                                                   |
| Member 6 — notifications         | `app/notifications.tsx`                                             | `routes.notifications`                         | none                                               | —                                                                      | Link with `routes.event` / `routes.groupChat` / `routes.feedback`. Notifications inform only; they never RSVP. Opened from Home's header.                                                                                   |

To add an endpoint: extend the Zod schema in `contracts.ts`, add the method to `BoroughBuddyApi`
in `client.ts`, implement it in both `mockClient.ts` and `remoteClient.ts`, and expose a hook in
`queries.ts` with a user-scoped query key.

## Tests

`pnpm test` runs:

- `contracts.test.ts`, `mockClient.test.ts`, `privacy.test.ts`: contract rules, the mock backend,
  and that no payload about other people contains area, availability, age, email, block lists,
  feedback, coordinates or cost fields.
- `onboarding.test.ts`, `onboarding.screen.test.tsx`: step schemas, resume logic, and the 8 screens
  end to end (validation, completion, reload).
- `home.screen.test.tsx`: Accept/Decline, "Not enough people nearby yet", invitations paused.
- `profile.screen.test.tsx`: edits persisting across a simulated reload, validation, safety
  actions, demo switcher, automatic sign-out after a demo reset.
- `components.test.tsx`, `utils.test.ts`: primitives, cards, env, dates, logger.

Screen tests render the real `app/` routes via `src/testing/renderApp.tsx`. `jest.setup.ts` swaps
`@/api/client` for the in-memory mock so tests never need the server; the real app always calls REST.

## Assumptions and unfinished work

- **Backend is a demo.** `../server` is an Express + Prisma mock: any OTP works, safety actions are
  recorded and acknowledged only (blocking doesn't change matching or groups, and a deletion
  request doesn't sign out or remove data). The one-tap demo switcher and Profile → Demo tools are
  mock-only and hidden when running against the REST API.
- **Pausing invitations** hides the whole Home feed in the mock, including meetups the user had
  already accepted. Whether accepted meetups should stay visible is an open product question.
- **Verified on web only** (desktop and a 390×844 viewport). Not yet run on a device or in Expo Go.
- 8 seeded venues (the curator-verified New Brunswick places from `../venues.json`) vs the spec's 15–25.
- Tabs are text-only (no icon set installed). Single-choice chips are announced as checkboxes.
- Onboarding keeps its resume pointer on the device, not the backend.
- Mock IDs and tokens aren't UUIDv7 or cryptographically random.
- The local `pnpm-workspace.yaml` should move to the root workspace when one exists.

### Authentication

The app uses the local server's mock email OTP: any email starts sign-in and any non-empty code
returns a session token. Tokens are stored in secure storage (AsyncStorage on web) and sent as
`Authorization: Bearer <token>`. `src/api/supabaseAuth.ts` records an earlier Supabase experiment
but is not wired into the app.
