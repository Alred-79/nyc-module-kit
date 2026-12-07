# Proposal: who owns what between the resident API and the Python coordinator

Status: **ownership of plan state decided Dec 7, 2026** (Rashida: the Python coordinator owns it). The rest is still a proposal for the team (section 2 of the launch plan). Nothing here is wired to the hosted resident API yet.

## The split

| Concern | Owner | Notes |
|---|---|---|
| Sign-in, sessions, invite redemption | Resident API | The coordinator never sees tokens or emails. |
| Building membership (one active building) | Resident API | It passes the caller's verified building record. The caller cannot choose it. |
| Name, email, apartment number, raw onboarding form, feedback text | Resident API | Never sent to the coordinator. `register_onboarding` refuses unknown fields so a leak fails loudly. |
| Block list | Resident API stores it | Sends the blocked user IDs with each onboarding update. |
| Matching profile (derived) | Coordinator | Built by `onboarding.profile_from_onboarding`. |
| Hard rules (adult, consent, opt-in, blocks, shared time, accessibility, walking limit, minimum pool size, same building) | Coordinator | Applied before scoring. A failed record gets a safe reason code and drops any older profile. |
| Weighted matching (35/25/25/10/5) and 4–6 person groups | Coordinator | `matching.find_candidate_groups`. |
| **Plan versions, responses, counters, approvals, quorum, confirmation** | **Coordinator (single source of truth)** | The resident API reads plan state through `list_matches` and the group card. It does not keep its own copy of plan versions or approvals. |
| Venue catalog review | Curator via Supabase | The coordinator reads only verified, free venues with verified hours. |
| Model copy (Deep Agents/Bedrock) | Coordinator, optional | Gets shared plan facts only. It never decides. |

## What the resident API sends on each onboarding save

`service.register_onboarding(user_id, onboarding, building, blocked_ids=[...])`, where:

- `user_id`: the signed-in Supabase user UUID (from the session, not the request body)
- `building`: `{"building_id", "lat", "lon"}` for the caller's one active, verified building. This is the building's own point, never an apartment.
- `blocked_ids`: user UUIDs this resident has blocked. Blocks are checked in both directions.
- `onboarding`: exactly these `profileInputSchema` fields, with `firstName` left out:

| Field | Becomes |
|---|---|
| `isAdult` (must be `true`) | adult check. No birth date is collected. |
| `optedInToPlanning` (must be `true`) | opt-in |
| `consentVersion` (must equal `onboarding.CONSENT_VERSION`) | consent check. Bump both sides together when the consent text changes. |
| `interests` (2–8 resident ids) | matcher tags (`board-games`→`board games`, `music`→`live music`, `movies`→`film`; the rest unchanged) |
| `accessibilityNeeds` | hard venue requirements: `step-free` uses the venue `step_free` flag. Other needs must appear in the venue's curator-set `accessibility` list. |
| `socialStyle` | social score (10%) |
| `availability` (weekday 0=Sun, building-local minutes) | day-part slots. A part of the day counts when a window overlaps it by 60+ minutes (morning 8–12, afternoon 12–17, evening 17–22). |
| `maxWalkMinutes` | travel limit = minutes × 80 m, from the building point |
| `maxGroupSize` | group never larger than any member's limit (and never above 6) |

Budget is fixed at 0 because every meetup is free.

## Decided

- **The Python coordinator is the single owner of plan state** (decided Dec 7, 2026). It owns plan versions, responses, approvals, quorum and confirmation. The resident API only authenticates, stores onboarding and renders cards. The resident app's own planner and `events`/`event_invites` tables must not keep a second copy of plan versions or approvals, because two owners would let approvals drift.

## Open questions for the team

1. **Consent version string.** `2026-12-01` is a placeholder. Use whatever the resident API stores.
2. **Accessibility needs other than step-free.** No venue has been reviewed for `low-sensory`, `hearing-support` or `nearby-restroom`, so residents who need them get no proposal until a curator adds those to the venue record. This is deliberate (hard rule), but the curator needs to know.
3. **Minimum pool size.** Kept at 15 opted-in residents per activity/time bucket. The only exemption is the host-configured four-person demo circle, which is logged every time it is used.

## Version rule (done)

Each accept records the version it was given for (`approved_versions`). `solve_group` counts only participants whose approval is for the current version, so an approval can never carry over to a later version, even if some code path forgets to clear it. A response for any other version returns `stale` with the current version number.

## New neighbor meetups

The owner host schedules `plan_neighbor_meetups` after registering resident
onboarding through the existing boundary. The coordinator proposes a new group
and time. On quorum it stores the event alongside the plan and delivers updated
cards. A resident can retrieve a confirmed event using `list_meetup_events` with
their authenticated identity. The host can index these events by `event_id`,
which stays stable during re-planning. Refresh on card updates and clear the
confirmed display when the card returns to proposal review.
