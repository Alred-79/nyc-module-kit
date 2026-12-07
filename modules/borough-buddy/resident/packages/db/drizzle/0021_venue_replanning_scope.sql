CREATE OR REPLACE FUNCTION public.replan_unavailable_agent_venue(
  p_event_id uuid,
  p_building_id uuid
)
RETURNS text
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  meetup events%ROWTYPE;
  selected_kind text;
  selected_place uuid;
  eligible_count integer;
  next_version integer;
BEGIN
  IF p_building_id IS DISTINCT FROM
      NULLIF(current_setting('app.building_id', true), '')::uuid THEN
    RAISE EXCEPTION 'BUILDING_SCOPE_REQUIRED' USING ERRCODE = '42501';
  END IF;

  SELECT e.* INTO meetup
    FROM events e
    WHERE e.id = p_event_id AND e.building_id = p_building_id
      AND e.source = 'agent' AND e.status IN ('draft', 'published')
      AND e.starts_at > now() + interval '48 hours'
    FOR UPDATE OF e;
  IF NOT FOUND THEN RETURN 'not_actionable'; END IF;

  IF (meetup.amenity_id IS NOT NULL AND EXISTS (
      SELECT 1 FROM amenities a JOIN buildings b ON b.id = a.building_id
      JOIN building_settings s ON s.building_id = b.id
      JOIN pilot_areas pa ON pa.id = b.pilot_area_id
      WHERE a.id = meetup.amenity_id AND a.building_id = p_building_id
        AND a.verification_status = 'verified' AND a.public_access
        AND a.expires_at > meetup.ends_at AND a.cost_cents = 0
        AND cardinality(a.restrictions) = 0
        AND (a.capacity IS NULL OR a.capacity >= meetup.capacity)
        AND ST_DWithin(a.location, b.location, s.radius_meters)
        AND ST_Covers(ST_SetSRID(ST_GeomFromGeoJSON(pa.boundary_geojson::text), 4326), a.location::geometry)
        AND public.venue_open_at(a.open_hours, meetup.starts_at, meetup.ends_at, meetup.timezone)
    )) OR (meetup.facility_id IS NOT NULL AND EXISTS (
      SELECT 1 FROM facilities f WHERE f.id = meetup.facility_id
        AND f.building_id = p_building_id AND f.active AND f.permission_confirmed
        AND cardinality(f.rules) = 0
        AND (f.capacity IS NULL OR f.capacity >= meetup.min_participants)
        AND public.venue_open_at(f.open_hours, meetup.starts_at, meetup.ends_at, meetup.timezone)
    )) THEN
    RETURN 'venue_still_valid';
  END IF;

  IF meetup.plan_version < 4 AND EXISTS (
      SELECT 1 FROM building_settings WHERE building_id = p_building_id AND agent_enabled
    ) THEN
    SELECT candidate.kind, candidate.id, candidate.eligible
      INTO selected_kind, selected_place, eligible_count
      FROM (
        SELECT 'amenity'::text AS kind, a.id,
          count(i.user_id)::integer AS eligible,
          ST_Distance(a.location, b.location) AS distance
        FROM amenities a
        JOIN buildings b ON b.id = p_building_id
        JOIN building_settings s ON s.building_id = b.id
        JOIN pilot_areas pa ON pa.id = b.pilot_area_id
        JOIN event_invites i ON i.event_id = meetup.id AND i.building_id = p_building_id
          AND i.status IN ('pending', 'accepted') AND i.expires_at > now()
        JOIN resident_profiles p ON p.building_id = i.building_id AND p.user_id = i.user_id
        JOIN memberships m ON m.building_id = i.building_id AND m.user_id = i.user_id AND m.active
        WHERE a.building_id = p_building_id AND a.id <> meetup.amenity_id
          AND a.verification_status = 'verified' AND a.public_access
          AND a.expires_at > meetup.ends_at AND a.cost_cents = 0
          AND cardinality(a.restrictions) = 0
          AND (a.capacity IS NULL OR a.capacity >= meetup.capacity)
          AND ST_DWithin(a.location, b.location, s.radius_meters)
          AND ST_Covers(ST_SetSRID(ST_GeomFromGeoJSON(pa.boundary_geojson::text), 4326), a.location::geometry)
          AND public.venue_open_at(a.open_hours, meetup.starts_at, meetup.ends_at, meetup.timezone)
          AND p.opted_in_to_planning AND p.adult_confirmed_at IS NOT NULL
          AND p.max_group_size >= meetup.min_participants
          AND p.max_walk_minutes * 80 >= ST_Distance(a.location, b.location)
          AND p.accessibility_needs <@ a.accessibility
          AND EXISTS (SELECT 1 FROM resident_interests ri WHERE ri.building_id = i.building_id
            AND ri.user_id = i.user_id AND ri.interest = ANY(meetup.activity_tags))
          AND EXISTS (SELECT 1 FROM availability_windows aw WHERE aw.building_id = i.building_id
            AND aw.user_id = i.user_id
            AND aw.weekday = extract(dow FROM meetup.starts_at AT TIME ZONE meetup.timezone)
            AND aw.start_minute <= extract(hour FROM meetup.starts_at AT TIME ZONE meetup.timezone) * 60
              + extract(minute FROM meetup.starts_at AT TIME ZONE meetup.timezone)
            AND aw.end_minute >= extract(hour FROM meetup.ends_at AT TIME ZONE meetup.timezone) * 60
              + extract(minute FROM meetup.ends_at AT TIME ZONE meetup.timezone))
          AND NOT EXISTS (SELECT 1 FROM resident_blocks rb
            JOIN event_invites peer ON peer.event_id = i.event_id AND peer.building_id = i.building_id
              AND peer.user_id = CASE WHEN rb.blocker_user_id = i.user_id
                THEN rb.blocked_user_id ELSE rb.blocker_user_id END
              AND peer.status IN ('pending', 'accepted')
            WHERE rb.building_id = i.building_id
              AND (rb.blocker_user_id = i.user_id OR rb.blocked_user_id = i.user_id))
        GROUP BY a.id, b.location
        HAVING count(i.user_id) >= meetup.min_participants

        UNION ALL

        SELECT 'facility'::text AS kind, f.id,
          count(i.user_id)::integer AS eligible, 0::double precision AS distance
        FROM facilities f
        JOIN event_invites i ON i.event_id = meetup.id AND i.building_id = p_building_id
          AND i.status IN ('pending', 'accepted') AND i.expires_at > now()
        JOIN resident_profiles p ON p.building_id = i.building_id AND p.user_id = i.user_id
        JOIN memberships m ON m.building_id = i.building_id AND m.user_id = i.user_id AND m.active
        WHERE f.building_id = p_building_id AND f.id <> meetup.facility_id
          AND f.active AND f.permission_confirmed AND cardinality(f.rules) = 0
          AND (f.capacity IS NULL OR f.capacity >= meetup.capacity)
          AND public.venue_open_at(f.open_hours, meetup.starts_at, meetup.ends_at, meetup.timezone)
          AND p.opted_in_to_planning AND p.adult_confirmed_at IS NOT NULL
          AND p.max_group_size >= meetup.min_participants
          AND p.accessibility_needs <@ f.accessibility
          AND EXISTS (SELECT 1 FROM resident_interests ri WHERE ri.building_id = i.building_id
            AND ri.user_id = i.user_id AND ri.interest = ANY(meetup.activity_tags))
          AND EXISTS (SELECT 1 FROM availability_windows aw WHERE aw.building_id = i.building_id
            AND aw.user_id = i.user_id
            AND aw.weekday = extract(dow FROM meetup.starts_at AT TIME ZONE meetup.timezone)
            AND aw.start_minute <= extract(hour FROM meetup.starts_at AT TIME ZONE meetup.timezone) * 60
              + extract(minute FROM meetup.starts_at AT TIME ZONE meetup.timezone)
            AND aw.end_minute >= extract(hour FROM meetup.ends_at AT TIME ZONE meetup.timezone) * 60
              + extract(minute FROM meetup.ends_at AT TIME ZONE meetup.timezone))
          AND NOT EXISTS (SELECT 1 FROM resident_blocks rb
            JOIN event_invites peer ON peer.event_id = i.event_id AND peer.building_id = i.building_id
              AND peer.user_id = CASE WHEN rb.blocker_user_id = i.user_id
                THEN rb.blocked_user_id ELSE rb.blocker_user_id END
              AND peer.status IN ('pending', 'accepted')
            WHERE rb.building_id = i.building_id
              AND (rb.blocker_user_id = i.user_id OR rb.blocked_user_id = i.user_id))
        GROUP BY f.id
        HAVING count(i.user_id) >= meetup.min_participants
      ) AS candidate
      ORDER BY candidate.eligible DESC, candidate.distance ASC, candidate.id
      LIMIT 1;
  END IF;

  next_version := meetup.plan_version + 1;
  IF selected_place IS NOT NULL THEN
    UPDATE events SET amenity_id = CASE WHEN selected_kind = 'amenity' THEN selected_place ELSE NULL END,
      facility_id = CASE WHEN selected_kind = 'facility' THEN selected_place ELSE NULL END,
      status = 'draft', plan_version = next_version, published_at = NULL,
      updated_at = now() WHERE id = meetup.id AND building_id = p_building_id;
    DELETE FROM event_rsvps WHERE event_id = meetup.id AND building_id = p_building_id;
    UPDATE event_invites SET status = 'pending', responded_at = NULL,
      expires_at = meetup.starts_at - interval '48 hours'
      WHERE event_id = meetup.id AND building_id = p_building_id
        AND status IN ('pending', 'accepted') AND expires_at > now();
    INSERT INTO notifications(id, building_id, user_id, event_id, type, title, body, dedupe_key)
      SELECT gen_random_uuid(), p_building_id, i.user_id, meetup.id, 'invitation',
        'A new meetup place is proposed',
        'The original public meeting place is unavailable. Review the updated place and respond again.',
        'venue-revised:' || meetup.id || ':' || next_version || ':' || i.user_id
      FROM event_invites i WHERE i.event_id = meetup.id AND i.building_id = p_building_id
        AND i.status = 'pending' AND i.expires_at > now()
      ON CONFLICT (dedupe_key) DO NOTHING;
    INSERT INTO audit_log(id, building_id, actor_type, action, subject_type, subject_id, metadata)
      VALUES (gen_random_uuid(), p_building_id, 'agent', 'agent.venue_replanned',
        'event', meetup.id, jsonb_build_object('version', next_version));
    RETURN 'replanned';
  END IF;

  UPDATE events SET status = 'cancelled', cancelled_at = now(),
    cancellation_reason = 'venue_unavailable', updated_at = now()
    WHERE id = meetup.id AND building_id = p_building_id;
  DELETE FROM event_rsvps WHERE event_id = meetup.id AND building_id = p_building_id;
  UPDATE event_invites SET status = 'expired' WHERE event_id = meetup.id
    AND building_id = p_building_id AND status IN ('pending', 'accepted');
  INSERT INTO notifications(id, building_id, user_id, event_id, type, title, body, dedupe_key)
    SELECT gen_random_uuid(), p_building_id, i.user_id, meetup.id, 'cancellation',
      'Meetup place unavailable',
      'The public venue can no longer be used, and there is no verified accessible replacement for this time. This meetup is cancelled.',
      'venue-cancelled:' || meetup.id || ':' || i.user_id
    FROM event_invites i WHERE i.event_id = meetup.id AND i.building_id = p_building_id
  ON CONFLICT (dedupe_key) DO NOTHING;
  INSERT INTO audit_log(id, building_id, actor_type, action, subject_type, subject_id, metadata)
    VALUES (gen_random_uuid(), p_building_id, 'agent', 'agent.venue_replan_unavailable',
      'event', meetup.id, jsonb_build_object('version', meetup.plan_version));
  RETURN 'cancelled';
END;
$$;

REVOKE ALL ON FUNCTION public.replan_unavailable_agent_venue(uuid, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.replan_unavailable_agent_venue(uuid, uuid) TO borough_worker;
