-- Weekday closures. closed_days lists whole weekdays (the Zimmerli on Monday and
-- Tuesday); closed_slots lists single day-parts such as 'fri-evening' for venues
-- that close early on some days. The coordinator skips a venue at any of these
-- times even when its part-of-day flag is open.
alter table public.borough_buddy_venues
  add column closed_days text[] not null default '{}'
    check (closed_days <@ array['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']::text[]),
  add column closed_slots text[] not null default '{}'
    check (array_to_string(closed_slots, ',') ~
      '^((mon|tue|wed|thu|fri|sat|sun)-(morning|afternoon|evening)(,|$))*$');
