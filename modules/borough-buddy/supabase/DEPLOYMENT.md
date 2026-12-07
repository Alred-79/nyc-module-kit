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

The mobile Supabase adapter requests an email OTP and then verifies the code.
The hosted project still uses Supabase's default email sender and default
magic-link template. The dashboard disables template editing until custom SMTP
is configured, and the current default template sends a link rather than the
code the app asks residents to enter. Do not present this as working email
sign-in yet.

To finish that path:

1. Configure a project-owned SMTP sender in Supabase Authentication settings.
2. Set both **Confirm sign up** and **Magic link or OTP** templates to include
   Supabase's `{{ .Token }}` value.
3. Set and allowlist the app's intended redirect URL if sign-in will use a
   magic link instead of a code.
4. Set `EXPO_PUBLIC_SUPABASE_URL` and
   `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY` in the mobile build environment.
5. Point `EXPO_PUBLIC_API_URL` at the Borough Buddy HTTP host. That host must
   validate Supabase bearer tokens before returning resident data.
6. Complete a sign-up and returning-user sign-in with a real inbox, then verify
   that the API maps the Supabase user ID to the coordinator identity.

Never put a Supabase secret key, SMTP password, database URL, or pseudonym key
in Expo settings, source control, or client logs. Store database and pseudonym
credentials in the host's secret manager. The hosted database was exercised
with its restricted runtime login, scoped card procedure, and a rollback-only
coordinator persistence smoke test. That verifies database connectivity and
authorization, not the email sender or the missing HTTP host.

## Apply to another project

Apply the three numbered migrations in order, followed by `seed.sql`. Use a
separate restricted login for the coordinator and keep certificate validation
enabled for the Supabase pooler connection. Re-running the seed is safe for
existing candidate IDs. Never mark a venue verified without a reviewer, a
current source URL, current hours, free/public access, house rules, and an
accessibility review.
