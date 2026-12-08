# Borough Buddy

Borough Buddy proposes small New Brunswick meetups from opted-in synthetic or demo profiles. Matching, event versions, venue ranking, quorum and building-group consent are deterministic code. The module does not own city reports; it consumes `route.affected` from enRoute and requires every participant to approve the changed plan version.

This implementation follows the approved [Borough Buddy spec](../../specs/borough-buddy.md) and fixed [shared contracts](../../plan/SHARED.md). It is a hackathon module, separate from the production app in the other repository.

## Current behavior

- Matching uses the agreed weights: proximity 35%, interests 25%, availability 25%, social preference 10%, and budget 5%. Hard exclusions include age under 18, no opt-in, suspension, blocks, missing shared time, and travel limits. Group size is 4–6; the minimum 15-person rule applies except for a logged four-person builder demo circle that the host must explicitly configure (an intent cannot grant itself this exemption).
- `post_intent`, `list_matches`, `respond`, `solve_group`, and `building_group_consents` are exposed in `service.py`. A counter makes a new plan version; it does not approve it. `solve_group` confirms only after at least four members approve the same version. Three counter rounds are allowed; a missed response deadline cancels the plan.
- The coordinator's `plan_neighbor_meetups` job uses opted-in residents’ onboarding interests and actual availability for the next week. It mixes residents from past groups, skips a candidate made up entirely of members of one previous group, and excludes overlapping commitments. It makes private invitations after checking the building, blocks, walking limits, accessibility, and a reviewed public venue. A resident can get at most one new invitation from a job run.
- For discovery invitations, the response that reaches quorum creates one event in the same database transaction. The event appears on the accepted residents' updated cards and via the authenticated `list_meetup_events` function. A route change requiring a new version removes the confirmed event from that view until the new version reaches its quorum, then reuses the event ID.
- `list_matches` and `solve_group` require host-supplied identity. Resident-facing plan records use per-plan pseudonyms, hide other members' declines, and return only aggregate acceptance counts; raw IDs remain in coordinator state and host-only lifecycle events.
- Public wrappers require the host to inject the signed-in actor out-of-band; client-provided `user_id` is ignored and identity is not a manifest tool argument. The owner host must supply authenticated identity and group scope.
- `route.affected` requires host authentication. A feasible replacement creates a new plan version, clears member responses, and requires each member to approve again. Report-triggered events require both report and verification references.
- With a host event publisher injected as `Service(event_sink=publish)`, every proposal, response, re-plan, and settlement emits one shared-contract `card.ready` card per participant. Cards use stable per-plan pseudonyms, hide other residents' declines, carry a hash-stamped public plan fact, and reuse a per-recipient dedupe key so the daily brief can replace an older version. Without the host publisher, events remain available in `service.events` for the local replay.
- The host also supplies `route_departure_limit(plan_id, venue_id, event)`. It checks candidate routes against each member's constraints and returns the earliest latest-departure time as a timezone-aware datetime, or `None` if any required route cannot be verified. The solver rejects unchecked candidates, shortens the meetup if required, and rejects counters that move the validated venue or extend the checked time. Without a feasible route it returns an explicit failure for the host to display and handle. The callback is private and the card receives only the public meetup schedule from the route check.
- The host can also supply `report_lookup(report_id, verification_id)`, wired to the owner's `report_query`, returning `{"report": Report, "verification": Verification}`. When a verified report causes a re-plan, the card's `update_source` (also in `list_matches`) then says where the change came from, in fixed wording, for example: *"Re-planned after a replayed elevator report, checked as verified. MTA elevator feed, as of 13:08 ET on Dec 12: disagrees with the report."* The line is built only from enumerated fields (origin label, report kind, result, official status) plus a sanitised source name and its as-of time. The verification `explanation`, the claim and the reporter are never shown. It appears only when both IDs match the event and the report and check are `verified`. Otherwise, or if the lookup fails, the re-plan still happens and the card keeps its generic reason. The line is display-only and cannot change a plan.
- Building consent is per member of a host-provisioned invited roster and can be withdrawn. Queries require the host's authorized group scope and return keyed pseudonyms/counts, not source member IDs. Production hosts must inject the same random pseudonym key from their secret store across workers; the local default key is process-local.
- `venues.json` has 17 New Brunswick places. A curator review on 2026-12-07 ([venue-review.md](venue-review.md)) verified 8: the New Brunswick Free Public Library, the Zimmerli Art Museum, and Buccleuch, Boyd, Feaster, Pittman, Kossuth and Liberty Square parks. Each records its `source_url`, `verified_at`, `reviewer` and an `hours_note`. The other 9 are held with a `review_note` and are never recommended. The matcher recommends only records marked verified with verified hours. Hours are modelled as morning, afternoon and evening flags plus `closed_days` (the Zimmerli on Mon–Tue, the library on Sunday) and `closed_slots` (the library's Fri and Sat evenings), which the matcher enforces. Re-review by 2027-01-06.
- Venue score: distance 50%, activity fit 30%, opening hours 20%. Weather is excluded because no forecast integration is implemented.
- Deep Agents drafts friendly copy from an allowlist of aggregate fields. Its filesystem, execution and subagent tools are hidden; it has no approval or notification ability. The model is AWS Bedrock Converse and each request carries `requestMetadata.module=borough-buddy`.
- `draft_member_counter(plan_id, version, request)` privately previews phrases like “busy until 3” or “start at 3 pm” for a signed-in participant. Borough Buddy parses the request locally and checks the shared window, plan version and venue rules. The host can wire `Service(counter_writer=draft_friendly_message)` for optional Bedrock copy using only the proposed group time and public venue. The resident must explicitly submit the structured counter through `respond`; model text cannot submit, approve or change it.
- E2B generates its own 20–1,000 made-up residents and runs the actual matcher source in a fresh sandbox with public traffic disabled. It caps the run at 300 seconds, validates the small summary returned, and destroys the sandbox in `finally`.

## Deploy

Hosting the API on Render and building the iOS app with EAS: [`DEPLOY.md`](DEPLOY.md).

## Run and verify

```bash
cd modules/borough-buddy
python3 -m unittest discover -v
```

Core matching and tests use only Python's standard library. Sponsor integrations are imported lazily and require their optional packages and account configuration only when called:

```bash
python3 -m pip install deepagents langchain-aws e2b-code-interpreter
```

Set `BOROUGH_BUDDY_BEDROCK_MODEL`, AWS Bedrock credentials, and `E2B_API_KEY` in the runtime environment only. No API keys or resident data are sent to E2B.

## Replay a group decision locally

From the repository root, run:

```bash
python3 modules/borough-buddy/replay.py --html /tmp/borough-buddy-route-replay.html
open /tmp/borough-buddy-route-replay.html
```

The coordinator confirms version 2, processes a synthetic route report through the replay validator, clears member responses for version 3, then confirms only after all four members explicitly accept. The terminal prints the same stages. The replay uses fictional residents, venues and report references. The owner still needs to connect the durable event bus and render these cards in the shared app; a replay of an actual enRoute event also needs verification.

Run `python3 modules/borough-buddy/replay.py --cross-group` from the repository root to see residents from two past groups receive a new proposal. The replay shows that three approvals create zero events and that a fourth approval creates the event.

Generate the 50-item review sheet with:

```bash
python3 modules/borough-buddy/evaluate_replans.py --csv /tmp/borough-buddy-review.csv
```

Each synthetic case records its expected and observed result. For each row, human reviewers record pass or fail for the route and meetup constraints, the clarity of the explanation, and whether private details stayed out of the output. Record a reviewer and a note for each failed or unclear case. Automated results are reported separately. Replace synthetic route inputs with approved official-history fixtures when available before submitting the shared demo evaluation. Ten poisoned-input checks are included in the module test suite for the shared attack suite handoff.

## Still required before the hackathon demo is complete

1. Reach 15–25 verified New Brunswick venues. Eight are verified; the held nine and further city parks need review. Step-free access is confirmed for two (the library and the Zimmerli, from their own accessibility pages). No venue is yet confirmed for `low-sensory`, `hearing-support` or `nearby-restroom`, so residents who need those get no proposal until a curator adds them with a source.
2. Demonstrate the emitted group cards through the shared app. The host
   registration is ready for the owner's durable bus, web app, and MCP server.

The live E2B run used 40 synthetic residents, produced six groups, and placed
34 residents. The adapter closed its sandbox when the run finished. The Deep
Agents copy writer and the separate planner activity suggestion were verified
with Amazon Nova Lite. The copy request carried the module tag and no callable
tools. Confirming a synthetic meetup still required four approvals.

No model call chooses a match, place, time, plan version, RSVP, or consent result.

## Blueprint cloud integration

The Blueprint Group 6 sprint PDFs specify Supabase and weighted matching. Their
coordinator section allows AI suggestions while reserving event decisions for
deterministic code. This module implements optional Bedrock activity suggestions
on the actual proposal path. The input is a fixed vocabulary of shared interests
supported by the selected venue. A valid output appears on the plan and card as
`suggested_activity`. The matcher, venue selection, event times and quorum stay
under the coordinator's deterministic checks. No credentials are needed for the
local deterministic path.

For a dedicated Supabase project, apply `supabase/migrations/202612070001_borough_buddy.sql`
`supabase/migrations/202612070002_coordinator_storage.sql`,
`supabase/migrations/202612070003_runtime_card_delivery.sql` and
`supabase/migrations/202612070004_venue_closed_days.sql` in order, followed by
`supabase/seed.sql` and the curator review `supabase/venue_review_2026-12-07.sql`.
The seed loads the 16 candidates for review. The database
exposes only free, reviewed venues with current verified hours. A curator records
the source and verification date before enabling a venue. Supabase Realtime can
deliver card changes to authenticated clients, with reads scoped to the recipient.

Set `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` in the host environment.
The restricted PostgreSQL login publishes cards through a narrowly granted function. Set `BOROUGH_BUDDY_BEDROCK_MODEL` and configure AWS credentials
to enable suggestions. Install `boto3` for the suggestion adapter. For a
short-lived local check, the SDK can read `AWS_BEARER_TOKEN_BEDROCK` from the
server environment. Set `AWS_DEFAULT_REGION` to the key's region and use an
available model or inference profile. The verified check used `us-east-2` and
`us.amazon.nova-lite-v1:0`.
Set `BOROUGH_BUDDY_ENABLE_MODEL_COPY=1` to enable Deep Agents copy in private
counter previews. Install `deepagents` and `langchain-aws` for this feature.
If copy generation fails, the structured counter remains available.

Install the PostgreSQL driver with `python3 -m pip install -r requirements-cloud.txt`.
Provision a dedicated PostgreSQL login that inherits `borough_buddy_runtime`, then
set its connection string as `BOROUGH_BUDDY_DATABASE_URL` on the server. For a hosted
project use a direct or session pooler connection with certificate verification.
Set `BOROUGH_BUDDY_PSEUDONYM_KEY` to a stable server-only hex key of at least 32
random bytes. All instances must use the same key.

To wire the coordinator into the shared host:

1. Call `install_cloud_service(bus, event_validator=..., route_departure_limit=...)`
   in `cloud_runtime.py` once during shared host startup. It registers the existing
   module functions, subscribes authenticated route handling, and saves Borough Buddy
   card projections through the restricted database procedure. The shared bus must
   provide `publish(topic, payload)` and `subscribe(topic, handler)`.
2. Validate each resident session using the returned adapter's `actor_id`. Pass
   the resulting UUID to resident operations and use that UUID when registering
   profiles. Pass the resident's own access token to `list_cards`.
3. Schedule `coordinator.store.flush_events(bus.publish)` to retry pending events.
   The coordinator also attempts immediate delivery after each committed write.
   A delivery can be repeated if the publisher succeeds and the acknowledgment
   fails. Consumers should dedupe by card ID, plan/version/sequence, or topic
   and its event identifiers as appropriate.
4. Pass `register_discovery_job` to `install_cloud_service` with a callback that registers
   the provided coordinator job in the owner's scheduler. Enable the job only for the
   reviewed pilot. Refresh older matching profiles from onboarding so they have
   exact availability for discovery. Use the existing host identity for `list_matches`, `respond`,
   and `list_meetup_events`. The cards carry the confirmed event for accepted
   members. The existing Render static demo and the separate Expo resident service
   use independent runtimes and do not currently call this coordinator.

Profiles, intents, plans, versioned responses, and building consent are stored
behind a private schema. Each mutation locks the coordinator state row and
commits its outgoing events in the same transaction. This uses one writer at a
time for the pilot. The venue catalog and recipient-scoped card projections are
the separate Data API surfaces. The hosted Supabase database is provisioned and
its three migrations plus the candidate seed are applied. The 2026-12-07 review
is in `supabase/venue_review_2026-12-07.sql`; until a curator runs it against the
hosted project, all 16 candidates there remain unverified. The mobile app supports the project's default
magic-link template and validates callback sessions. The hosted project
allowlists the standalone callback. Supabase's default mail sender only reaches project-team
addresses and is limited to two messages per hour, so custom SMTP and the
Borough Buddy HTTP host are still needed for a resident pilot, alongside
curator venue reviews.
See [`supabase/DEPLOYMENT.md`](supabase/DEPLOYMENT.md) for the verified setup and
remaining steps.
