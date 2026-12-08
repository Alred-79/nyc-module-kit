-- Curator-confirmed accessibility features a resident can require at onboarding
-- (onboarding.ACCESSIBILITY_NEEDS other than step-free, which uses step_free).
-- A need is matched only when it is listed here; unknown means not listed.
-- The source and review date for any claim are kept with the curator review.
alter table public.borough_buddy_venues
  add column accessibility text[] not null default '{}'
    check (accessibility <@ array['low-sensory', 'hearing-support', 'nearby-restroom']::text[]),
  add column accessibility_source_url text,
  add column accessibility_reviewed_at date,
  add check ((step_free is not true and accessibility = '{}')
             or (accessibility_source_url is not null and accessibility_reviewed_at is not null));
