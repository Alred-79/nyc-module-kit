-- Apply to a Borough Buddy Supabase project. Catalog writes are curator only.
create table public.borough_buddy_venues (
  venue_id text primary key,
  name text not null,
  kind text not null,
  lat double precision not null check (lat between -90 and 90),
  lon double precision not null check (lon between -180 and 180),
  free boolean not null default false,
  indoor boolean not null,
  step_free boolean,
  "open" jsonb not null check (jsonb_typeof("open") = 'object'),
  good_for text[] not null default '{}',
  verified boolean not null default false,
  opening_hours_verified boolean not null default false,
  verified_at timestamptz,
  source_url text,
  check (not verified or (verified_at is not null and source_url is not null))
);

create table public.borough_buddy_cards (
  dedupe_key text primary key,
  user_id uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null,
  card jsonb not null check (jsonb_typeof(card) = 'object')
);
create index borough_buddy_cards_recipient_idx
  on public.borough_buddy_cards (user_id, created_at desc);

alter table public.borough_buddy_venues enable row level security;
alter table public.borough_buddy_cards enable row level security;
revoke all on public.borough_buddy_venues, public.borough_buddy_cards
  from public, anon, authenticated;
grant select on public.borough_buddy_venues to anon, authenticated;
grant select on public.borough_buddy_cards to authenticated;
grant select, insert, update on public.borough_buddy_venues, public.borough_buddy_cards
  to service_role;

create policy borough_buddy_current_venues on public.borough_buddy_venues
  for select to anon, authenticated
  using (verified and opening_hours_verified and free
    and verified_at between now() - interval '30 days' and now());
create policy borough_buddy_own_cards on public.borough_buddy_cards
  for select to authenticated using ((select auth.uid()) = user_id);

alter publication supabase_realtime add table public.borough_buddy_cards;

-- Preserve the latest projection when a prior delivery is retried.
create function public.borough_buddy_store_card(
  p_dedupe_key text, p_user_id uuid, p_created_at timestamptz, p_card jsonb
)
returns void language sql security invoker set search_path = '' as $$
  insert into public.borough_buddy_cards as existing (dedupe_key, user_id, created_at, card)
  values (p_dedupe_key, p_user_id, p_created_at, p_card)
  on conflict (dedupe_key) do update
    set created_at = excluded.created_at, card = excluded.card
    where existing.user_id = excluded.user_id and existing.created_at <= excluded.created_at;
$$;
revoke all on function public.borough_buddy_store_card(text, uuid, timestamptz, jsonb)
  from public, anon, authenticated;
grant execute on function public.borough_buddy_store_card(text, uuid, timestamptz, jsonb)
  to service_role;
