-- Give the private coordinator login only the ability to publish its card projection.
create function borough_buddy_private.store_card(
  p_dedupe_key text, p_user_id uuid, p_created_at timestamptz, p_card jsonb
)
returns void language plpgsql security definer set search_path = '' as $$
begin
  if p_card->>'user_id' is distinct from p_user_id::text
    or p_card->>'dedupe_key' is distinct from p_dedupe_key
    or (p_card->>'created_at')::timestamptz is distinct from p_created_at then
    raise exception 'Card envelope does not match its recipient, key, or timestamp';
  end if;
  perform public.borough_buddy_store_card(p_dedupe_key, p_user_id, p_created_at, p_card);
end;
$$;
revoke all on function borough_buddy_private.store_card(text, uuid, timestamptz, jsonb)
  from public, anon, authenticated, service_role;
grant execute on function borough_buddy_private.store_card(text, uuid, timestamptz, jsonb)
  to borough_buddy_runtime;
