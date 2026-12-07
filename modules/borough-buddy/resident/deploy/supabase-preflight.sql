-- Run as the Borough Buddy project's postgres owner before the resident migrations.
-- Existing grants (including the existing card and venue integration) stay intact.
BEGIN;

DO $$
BEGIN
  IF current_user <> 'postgres' THEN
    RAISE EXCEPTION 'Run this preflight as the Supabase project postgres owner';
  END IF;

  IF to_regclass('public.schema_migrations') IS NOT NULL THEN
    RAISE EXCEPTION 'Resident migrations already exist; audit existing grants before proceeding';
  END IF;

  IF NOT EXISTS (SELECT FROM pg_available_extensions WHERE name = 'postgis') THEN
    RAISE EXCEPTION 'PostGIS is unavailable on this project';
  END IF;

  IF EXISTS (
    SELECT 1 FROM pg_extension e
    JOIN pg_namespace n ON n.oid = e.extnamespace
    WHERE e.extname = 'postgis' AND n.nspname <> 'public'
  ) THEN
    RAISE EXCEPTION 'PostGIS is already installed outside public; use a separate project or adapt the migrations to that schema';
  END IF;
END
$$;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  REVOKE ALL ON TABLES FROM anon, authenticated, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  REVOKE ALL ON SEQUENCES FROM anon, authenticated, service_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  REVOKE ALL ON FUNCTIONS FROM anon, authenticated, service_role;
ALTER DEFAULT PRIVILEGES
  REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;

COMMIT;
