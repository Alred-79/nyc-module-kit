# Supabase deployment status

## Hosted project

The Borough Buddy Supabase project is provisioned in `us-east-1` (project ref
`zqqwjrajbvrsaictahom`). Migrations `202612070001_borough_buddy.sql` through
`202612070003_runtime_card_delivery.sql` and `seed.sql` have been applied. The
seed created 16 New Brunswick venue candidates. They are all unverified, so the
public venue query correctly returns no recommendations until a curator checks
and approves them.

The private `borough_buddy_private` schema stores coordinator snapshots and its
event outbox. Expo clients cannot read it. Resident card projections are in the
public schema with row-level security limiting reads to the card recipient.
The coordinator uses a separate PostgreSQL login inheriting
`borough_buddy_runtime`; the Supabase owner/database password is not a runtime
credential.

## Remaining setup for resident sign-in

The Expo app now requests a Supabase magic link and accepts the returned deep
link at `boroughbuddy://auth/callback` in a standalone build. It validates the
access token against Supabase Auth before saving the access and refresh tokens
securely. The standalone callback URI `boroughbuddy://auth/callback` is now
present in **Authentication → URL Configuration → Redirect URLs**. This was
visually verified in the hosted project on 2026-12-07. Expo Go or web
development may produce a different URL, which must also be allowlisted before
using those environments. The standalone app's scheme is `boroughbuddy` in
`mobile/app.json`.

### Internal test accounts do not need custom SMTP

For an internal demo, use test accounts whose email addresses belong to members
of the Supabase project's organization. The default Supabase sender can deliver
their magic links without a separate SMTP provider, but it is limited to two
messages per hour and has no delivery SLA. Reuse a recently received link or
wait for the limit to reset if the team hits that cap. The Expo mock mode also
has fictional resident accounts, but those do not exercise Supabase Auth or
the hosted database.

Custom SMTP is only required before sending sign-in links to pilot residents
outside the Supabase organization. See the official [passwordless email
guide](https://supabase.com/docs/guides/auth/auth-email-passwordless) and
[custom SMTP guide](https://supabase.com/docs/guides/auth/auth-smtp) for the
current provider rules.

The adapter retains an optional code-verification path. Supabase sends a code
only after the relevant email templates include `{{ .Token }}`. The dashboard
requires custom SMTP before those templates can be edited. The app currently
uses magic links by default.

Remaining sign-in setup:

1. Add the generated redirect for the development environment being tested,
   if it differs from `boroughbuddy://auth/callback`.
2. For team-only testing, use organization-member test addresses with the
   default Supabase sender. Before inviting non-team pilot residents, configure
   a project-owned SMTP sender in Supabase Authentication settings.
3. Set `EXPO_PUBLIC_SUPABASE_URL` and
   `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY` in the mobile build environment.
4. Point `EXPO_PUBLIC_API_URL` at the Borough Buddy HTTP host. That host must
   validate Supabase bearer tokens before returning resident data.
   Register the module with `install_cloud_service` in `cloud_runtime.py`
   to connect authenticated route events and recipient card delivery.
5. Complete a sign-up and returning-user sign-in with a real inbox, then verify
   that the API maps the Supabase user ID to the coordinator identity.

Never put a Supabase secret key, SMTP password, database URL, or pseudonym key
in Expo settings, source control, or client logs. Store database and pseudonym
credentials in the host's secret manager. The hosted database was exercised
with its restricted runtime login, scoped card procedure, and a rollback-only
coordinator persistence smoke test. Adapter tests cover magic-link callback
validation. Neither check verifies delivery to a real inbox or the missing HTTP
host.

The full PostgreSQL integration suite has also run against a fresh local
database with all three migrations and the venue seed. It confirmed that the
host bus delivers confirmed cards through the restricted runtime procedure
and that only each intended recipient can read their card. For this check,
provide `BOROUGH_BUDDY_TEST_DATABASE_URL` as a restricted runtime login and
`BOROUGH_BUDDY_TEST_ADMIN_DATABASE_URL` as the owner of the same disposable
`bb_disposable_*` database. The test inserts synthetic Auth users and uses
`request.jwt.claim.sub` to select the test recipient. Keep both test
connections pointed at the disposable database.

## Apply to another project

Apply the three numbered migrations in order, followed by `seed.sql`. Use a
separate restricted login for the coordinator and keep certificate validation
enabled for the Supabase pooler connection. Re-running the seed is safe for
existing candidate IDs. Never mark a venue verified without a reviewer, a
current source URL, current hours, free/public access, house rules, and an
accessibility review.
