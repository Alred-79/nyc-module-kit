# Resident API and worker

Run the API and worker on a host that can keep both services running. Use PostgreSQL 16+ with PostGIS, the role setup in `packages/db/docker-init/01-roles.sql` adapted to your host with unique generated role credentials, and the forward migrations in `packages/db/drizzle`. Apply migrations with a separate operator account before starting either service. Do not copy the development role passwords to a hosted database.

On Supabase, run `deploy/supabase-preflight.sql` as the project owner before the first resident migration. It prevents automatic grants to hosted Data API roles and leaves existing card and venue grants in place. Keep the four runtime logins distinct and configure them outside source control.

Set `DATABASE_URL`, `AUTH_DATABASE_URL`, `AUTH_SECRET`, `AUTH_BASE_URL`, `CLIENT_ORIGIN` in `deploy/api.env`. For email over HTTPS, set `RESEND_API_KEY` and `EMAIL_FROM` on a verified sending domain. For SMTP on a host that supports it, set `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURE`, `SMTP_USER`, `SMTP_PASSWORD`, and `SMTP_FROM`. Keep these values in the API environment. Set `WORKER_DATABASE_URL` and `AGENT_DATABASE_URL` in `deploy/worker.env`. Set `BOROUGH_BUDDY_MODEL_ENABLED=true` and `AWS_BEARER_TOKEN_BEDROCK` in the worker environment to use Nova Lite. Keep `GLOBAL_AGENT_ENABLED=false` until the operator has reviewed the pilot boundary, building and venues.

For a pilot without email delivery, set `BOROUGH_BUDDY_AUTH_MODE=password` on the API and `EXPO_PUBLIC_BOROUGH_BUDDY_AUTH_MODE=password` when exporting the resident app. Use this on a fresh pilot environment so accounts from an earlier OTP deployment retain their original sign-in flow. Better Auth hashes passwords, and the separate building invite still controls membership. Email addresses are unverified and cannot recover passwords in this mode.

Use `docker compose -f deploy/compose.yaml up -d --build`. Serve the API over HTTPS through a reverse proxy on the host, forwarding to `127.0.0.1:4000`. Point the Expo bundle's `EXPO_PUBLIC_API_URL` at that HTTPS URL. Use `/health` to check the process and confirm an invited test account can sign in and access its own building. Inspect an audited coordinator run for `ranking: bedrock_selected` after pilot data and the worker are enabled.

## Render web service

The example Blueprint in `deploy/render.yaml` builds Expo and serves its output through the same HTTPS service as the API. Render supplies the public URL. Use the Supabase session pooler and upload its CA certificate as a secret file named `supabase-ca.crt`. Both runtime database URLs must use `sslmode=verify-full` and `sslrootcert=/etc/secrets/supabase-ca.crt`. Provide only the API and auth logins to this service. Run the worker separately on an always-on host.
