-- The coordinator connects over PostgreSQL with a dedicated login that inherits this role.
create role borough_buddy_runtime nologin;
create schema borough_buddy_private;
revoke all on schema borough_buddy_private from public, anon, authenticated, service_role;
grant usage on schema borough_buddy_private to borough_buddy_runtime;

create table borough_buddy_private.coordinator_state (
  singleton boolean primary key default true check (singleton),
  state jsonb not null check (jsonb_typeof(state) = 'object')
);
insert into borough_buddy_private.coordinator_state (state) values ('{}');

create table borough_buddy_private.outbox (
  seq bigint generated always as identity primary key,
  topic text not null,
  payload jsonb not null check (jsonb_typeof(payload) = 'object')
);

revoke all on all tables in schema borough_buddy_private from public, anon, authenticated, service_role;
grant select, update on borough_buddy_private.coordinator_state to borough_buddy_runtime;
grant select, insert, delete on borough_buddy_private.outbox to borough_buddy_runtime;
grant usage on all sequences in schema borough_buddy_private to borough_buddy_runtime;
