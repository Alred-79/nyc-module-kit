-- Curator review of the New Brunswick candidates, 2026-12-07 (reviewer: Arnav2006-git).
-- Evidence for each venue: modules/borough-buddy/venue-review.md.
-- Run after seed.sql and migrations 202612070004 and 202612070005 with a curator/service role. It adds Liberty Square
-- Park, verifies these eight rows and keeps the other nine candidates unverified. The public venue policy hides a venue
-- 30 days after verified_at, so re-review and re-run with a new date by 2027-01-06.
begin;

-- Liberty Square Park opened in 2025 and is not in seed.sql; add it as a candidate first.
insert into public.borough_buddy_venues
  (venue_id, name, kind, lat, lon, free, indoor, step_free, "open", good_for)
values
  ('nb-liberty-square-park', 'Liberty Square Park', 'park', 40.4943, -74.4423, true, false, null,
   '{"morning": true, "afternoon": true, "evening": false}', '{dogs,photography}')
on conflict (venue_id) do nothing;

update public.borough_buddy_venues as v
set verified = true,
    opening_hours_verified = true,
    verified_at = timestamptz '2026-12-07 12:00:00-05',
    source_url = r.source_url,
    lat = coalesce(r.lat, v.lat),
    lon = coalesce(r.lon, v.lon)
from (values
  ('nb-free-public-library', 'https://nbfpl.org/', null::double precision, null::double precision),
  ('nb-zimmerli', 'https://zimmerli.rutgers.edu/visit', null, null),
  ('nb-buccleuch-park', 'https://library.municode.com/nj/new_brunswick', null, null),
  ('nb-boyd-park', 'https://newbrunswick.com/pub/listing/profile/255/outdoor_parks_amp_nature/Boyd+Park', null, null),
  ('nb-feaster-park', 'https://library.municode.com/nj/new_brunswick', 40.4846, -74.4428),
  ('nb-pittman-park', 'https://www.tpl.org/?p=73033', 40.4845, -74.4443),
  ('nb-kossuth-park', 'https://njparcels.com/property/1213/418/54', 40.4957, -74.4544),
  ('nb-liberty-square-park', 'https://magic983.com/2025/10/24/new-brunswick-opens-4m-liberty-square-park-on-former-garage-site/', null, null)
) as r(venue_id, source_url, lat, lon)
where v.venue_id = r.venue_id;

-- Weekday closures (needs migration 202612070004_venue_closed_days.sql).
update public.borough_buddy_venues set closed_days = '{mon,tue}' where venue_id = 'nb-zimmerli';
update public.borough_buddy_venues set closed_days = '{sun}', closed_slots = '{fri-evening,sat-evening}'
  where venue_id = 'nb-free-public-library';

-- Step-free access confirmed on the venues' own accessibility pages
-- (needs migration 202612070005_venue_accessibility.sql).
update public.borough_buddy_venues
set step_free = true, accessibility_source_url = 'https://nbfpl.org/services/accessibility',
    accessibility_reviewed_at = date '2026-12-07'
where venue_id = 'nb-free-public-library';
update public.borough_buddy_venues
set step_free = true, accessibility_source_url = 'https://zimmerli.rutgers.edu/node/102',
    accessibility_reviewed_at = date '2026-12-07'
where venue_id = 'nb-zimmerli';

-- Expect exactly eight reviewed rows; abort otherwise.
do $$
begin
  if (select count(*) from public.borough_buddy_venues
      where verified and verified_at = timestamptz '2026-12-07 12:00:00-05') <> 8 then
    raise exception 'venue review: expected 8 updated venues';
  end if;
end $$;

commit;
