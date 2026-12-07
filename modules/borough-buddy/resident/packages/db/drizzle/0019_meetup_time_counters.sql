ALTER TABLE public.events ADD COLUMN plan_version integer NOT NULL DEFAULT 1
  CHECK (plan_version BETWEEN 1 AND 4);

ALTER FUNCTION public.respond_to_event_invite(uuid, text) RENAME TO respond_to_event_invite_internal;

CREATE FUNCTION public.respond_to_event_invite_versioned(
  p_event_id uuid, p_response text, p_version integer
)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path = public
AS $$
DECLARE
  version integer;
BEGIN
  SELECT e.plan_version INTO version
    FROM events e JOIN event_invites i ON i.event_id = e.id AND i.building_id = e.building_id
    WHERE e.id = p_event_id
      AND e.building_id = NULLIF(current_setting('app.building_id', true), '')::uuid
      AND i.user_id = NULLIF(current_setting('app.user_id', true), '')::uuid
    FOR UPDATE OF e;
  IF NOT FOUND THEN RAISE EXCEPTION 'INVITATION_NOT_FOUND' USING ERRCODE = 'P0002'; END IF;
  IF version IS DISTINCT FROM p_version THEN
    RAISE EXCEPTION 'PLAN_CHANGED' USING ERRCODE = 'P0001';
  END IF;
  RETURN public.respond_to_event_invite_internal(p_event_id, p_response);
END;
$$;

CREATE FUNCTION public.respond_to_event_invite(p_event_id uuid, p_response text)
RETURNS jsonb LANGUAGE sql SECURITY DEFINER SET search_path = public
AS $$
  SELECT public.respond_to_event_invite_versioned(p_event_id, p_response, 1);
$$;

CREATE FUNCTION public.counter_meetup_time(
  p_event_id uuid, p_version integer, p_delay_minutes integer, p_submit boolean
)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path = public
AS $$
DECLARE
  actor uuid := NULLIF(current_setting('app.user_id', true), '')::uuid;
  building uuid := NULLIF(current_setting('app.building_id', true), '')::uuid;
  draft events%ROWTYPE;
  revised_start timestamptz;
  revised_end timestamptz;
  local_start timestamp;
  local_end timestamp;
  venue_hours jsonb;
  supported integer;
BEGIN
  SELECT e.* INTO draft FROM events e
    JOIN event_invites i ON i.event_id = e.id AND i.building_id = e.building_id
    JOIN memberships m ON m.building_id = i.building_id AND m.user_id = i.user_id AND m.active
    WHERE e.id = p_event_id AND e.building_id = building AND i.user_id = actor
      AND i.status IN ('pending', 'accepted') AND i.expires_at > now()
    FOR UPDATE OF e;
  IF NOT FOUND THEN RAISE EXCEPTION 'INVITATION_NOT_FOUND' USING ERRCODE = 'P0002'; END IF;
  IF draft.plan_version IS DISTINCT FROM p_version THEN
    RAISE EXCEPTION 'PLAN_CHANGED' USING ERRCODE = 'P0001';
  END IF;
  IF draft.status <> 'draft' OR draft.source <> 'agent' OR draft.plan_version >= 4
    OR p_delay_minutes IS NULL OR p_delay_minutes NOT IN (30, 60, 90)
    OR NOT EXISTS (SELECT 1 FROM building_settings WHERE building_id = building AND agent_enabled)
  THEN RAISE EXCEPTION 'COUNTER_CLOSED' USING ERRCODE = 'P0001'; END IF;

  revised_start := draft.starts_at + make_interval(mins => p_delay_minutes);
  revised_end := draft.ends_at + make_interval(mins => p_delay_minutes);
  local_start := revised_start AT TIME ZONE draft.timezone;
  local_end := revised_end AT TIME ZONE draft.timezone;
  IF local_start::date <> local_end::date OR local_end::time > time '22:00'
    OR revised_start > now() + interval '30 days'
  THEN RAISE EXCEPTION 'COUNTER_UNAVAILABLE' USING ERRCODE = 'P0001'; END IF;

  IF draft.amenity_id IS NOT NULL THEN
    SELECT a.open_hours INTO venue_hours FROM amenities a
      JOIN buildings b ON b.id = a.building_id
      JOIN building_settings s ON s.building_id = b.id
      JOIN pilot_areas pa ON pa.id = b.pilot_area_id
      WHERE a.id = draft.amenity_id AND a.building_id = building AND a.public_access
        AND b.active AND a.verification_status = 'verified' AND a.expires_at > revised_end
        AND a.cost_cents = 0 AND cardinality(a.restrictions) = 0
        AND (a.capacity IS NULL OR a.capacity >= draft.capacity)
        AND ST_DWithin(a.location, b.location, s.radius_meters)
        AND ST_Covers(ST_SetSRID(ST_GeomFromGeoJSON(pa.boundary_geojson::text), 4326), a.location::geometry);
  ELSE
    SELECT f.open_hours INTO venue_hours FROM facilities f
      WHERE f.id = draft.facility_id AND f.building_id = building AND f.active
        AND f.permission_confirmed AND cardinality(f.rules) = 0
        AND (f.capacity IS NULL OR f.capacity >= draft.capacity);
  END IF;
  IF venue_hours IS NULL OR NOT public.venue_open_at(venue_hours, revised_start, revised_end, draft.timezone)
  THEN RAISE EXCEPTION 'COUNTER_UNAVAILABLE' USING ERRCODE = 'P0001'; END IF;

  SELECT count(*) INTO supported FROM event_invites i
    JOIN resident_profiles p USING (building_id, user_id)
    JOIN memberships m USING (building_id, user_id)
    WHERE i.event_id = draft.id AND i.building_id = building
      AND i.status IN ('pending', 'accepted') AND i.expires_at > now()
      AND m.active AND p.opted_in_to_planning AND p.adult_confirmed_at IS NOT NULL
      AND p.max_group_size >= draft.min_participants
      AND EXISTS (SELECT 1 FROM resident_interests ri WHERE ri.building_id = building
        AND ri.user_id = i.user_id AND ri.interest = ANY(draft.activity_tags))
      AND EXISTS (SELECT 1 FROM availability_windows aw WHERE aw.building_id = building
        AND aw.user_id = i.user_id AND aw.weekday = extract(dow FROM local_start)
        AND aw.start_minute <= extract(hour FROM local_start) * 60 + extract(minute FROM local_start)
        AND aw.end_minute >= extract(hour FROM local_end) * 60 + extract(minute FROM local_end))
      AND NOT EXISTS (SELECT 1 FROM event_rsvps r JOIN events other ON other.id = r.event_id
        WHERE r.building_id = building AND r.user_id = i.user_id AND r.status = 'going'
          AND other.status = 'published' AND other.starts_at < revised_end AND other.ends_at > revised_start);
  IF supported < draft.min_participants
  THEN RAISE EXCEPTION 'COUNTER_UNAVAILABLE' USING ERRCODE = 'P0001'; END IF;

  IF p_submit THEN
    UPDATE events SET starts_at = revised_start, ends_at = revised_end,
      plan_version = draft.plan_version + 1, updated_at = now() WHERE id = draft.id;
    UPDATE event_invites SET status = 'pending', responded_at = NULL,
      expires_at = revised_start - interval '48 hours'
      WHERE event_id = draft.id AND building_id = building
        AND status IN ('pending', 'accepted') AND expires_at > now();
    INSERT INTO notifications(id, building_id, user_id, event_id, type, title, body, dedupe_key)
      SELECT gen_random_uuid(), building, i.user_id, draft.id, 'invitation',
        'A new time was proposed', 'Review the updated time and respond again.',
        'proposal-revised:' || draft.id || ':' || (draft.plan_version + 1) || ':' || i.user_id
      FROM event_invites i WHERE i.event_id = draft.id AND i.building_id = building
        AND i.status = 'pending' AND i.expires_at > now()
      ON CONFLICT (dedupe_key) DO NOTHING;
    INSERT INTO audit_log(id, building_id, actor_type, actor_id, action, subject_type, subject_id, metadata)
      VALUES (gen_random_uuid(), building, 'resident', actor, 'event.time_counter_submitted',
        'event', draft.id, jsonb_build_object('version', draft.plan_version + 1));
  END IF;

  RETURN jsonb_build_object('version', draft.plan_version + CASE WHEN p_submit THEN 1 ELSE 0 END,
    'startsAt', revised_start, 'endsAt', revised_end);
END;
$$;

REVOKE ALL ON FUNCTION public.respond_to_event_invite_internal(uuid, text) FROM PUBLIC, borough_api;
REVOKE ALL ON FUNCTION public.respond_to_event_invite(uuid, text) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.respond_to_event_invite_versioned(uuid, text, integer) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.counter_meetup_time(uuid, integer, integer, boolean) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.respond_to_event_invite_versioned(uuid, text, integer) TO borough_api;
GRANT EXECUTE ON FUNCTION public.respond_to_event_invite(uuid, text) TO borough_api;
GRANT EXECUTE ON FUNCTION public.counter_meetup_time(uuid, integer, integer, boolean) TO borough_api;
