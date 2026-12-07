CREATE OR REPLACE FUNCTION public.prepare_agent_event(p_event jsonb)
RETURNS uuid
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_event_id uuid;
  event_row events%ROWTYPE;
  follow_up_id uuid;
  invitation_count integer;
  diverse_group_count integer;
  history_count integer;
  active_limit integer;
  active_count integer;
BEGIN
  v_event_id := public.publish_agent_event(p_event);
  UPDATE events
  SET status = 'draft', published_at = NULL
  WHERE id = v_event_id
  RETURNING * INTO event_row;

  IF event_row.capacity > 6 OR event_row.capacity < event_row.min_participants THEN
    RAISE EXCEPTION 'POLICY_REJECTED' USING ERRCODE = 'P0001';
  END IF;

  SELECT s.max_active_events INTO active_limit
  FROM building_settings s WHERE s.building_id = event_row.building_id;
  SELECT count(*)::integer INTO active_count
  FROM events e
  WHERE e.building_id = event_row.building_id
    AND e.id <> v_event_id
    AND (
      e.status = 'published'
      OR (e.status = 'draft' AND EXISTS (
        SELECT 1 FROM event_invites i WHERE i.event_id = e.id
      ))
    );
  IF active_count >= active_limit THEN
    RAISE EXCEPTION 'POLICY_REJECTED' USING ERRCODE = 'P0001';
  END IF;

  SELECT previous.id INTO follow_up_id
  FROM events previous
  WHERE previous.building_id = event_row.building_id
    AND previous.status = 'completed'
    AND previous.category = event_row.category
    AND previous.ends_at < event_row.starts_at
    AND previous.ends_at >= event_row.starts_at - interval '30 days'
    AND (
      SELECT count(*) FROM event_feedback f
      WHERE f.event_id = previous.id AND f.would_meet_again = true
    ) >= event_row.min_participants
  ORDER BY previous.ends_at DESC
  LIMIT 1;

  UPDATE events SET follow_up_event_id = follow_up_id WHERE id = v_event_id;

  INSERT INTO event_invites (
    id, building_id, event_id, user_id, status, expires_at
  )
  SELECT gen_random_uuid(), event_row.building_id, v_event_id, candidates.user_id,
    'pending', event_row.starts_at - interval '48 hours'
  FROM (
    WITH eligible AS (
      SELECT rp.user_id,
        EXISTS (
          SELECT 1 FROM event_feedback f
          WHERE f.event_id = follow_up_id
            AND f.user_id = rp.user_id
            AND f.would_meet_again = true
        ) AS wants_to_repeat,
        (
          SELECT previous.id
          FROM event_rsvps r
          JOIN events previous ON previous.id = r.event_id
            AND previous.building_id = r.building_id
          WHERE r.building_id = rp.building_id AND r.user_id = rp.user_id
            AND r.status = 'going'
            AND previous.status IN ('published', 'completed')
            AND previous.ends_at < event_row.starts_at
          ORDER BY previous.ends_at DESC, previous.id DESC
          LIMIT 1
        ) AS prior_group_id
      FROM resident_profiles rp
      JOIN memberships m ON m.building_id = rp.building_id
        AND m.user_id = rp.user_id AND m.active = true
      WHERE rp.building_id = event_row.building_id
        AND rp.opted_in_to_planning = true
        AND rp.max_group_size >= event_row.min_participants
        AND EXISTS (
          SELECT 1 FROM resident_interests ri
          WHERE ri.building_id = rp.building_id AND ri.user_id = rp.user_id
            AND ri.interest = ANY(event_row.activity_tags)
        )
        AND EXISTS (
          SELECT 1 FROM availability_windows aw
          WHERE aw.building_id = rp.building_id AND aw.user_id = rp.user_id
            AND aw.weekday = extract(dow FROM (event_row.starts_at AT TIME ZONE event_row.timezone))::integer
            AND aw.start_minute <= (
              extract(hour FROM (event_row.starts_at AT TIME ZONE event_row.timezone))::integer * 60
              + extract(minute FROM (event_row.starts_at AT TIME ZONE event_row.timezone))::integer
            )
            AND aw.end_minute >= (
              extract(hour FROM (event_row.ends_at AT TIME ZONE event_row.timezone))::integer * 60
              + extract(minute FROM (event_row.ends_at AT TIME ZONE event_row.timezone))::integer
            )
        )
        AND (
          CASE
            WHEN event_row.amenity_id IS NOT NULL THEN EXISTS (
              SELECT 1 FROM amenities a
              WHERE a.id = event_row.amenity_id
                AND rp.accessibility_needs <@ a.accessibility
            )
            WHEN event_row.facility_id IS NOT NULL THEN EXISTS (
              SELECT 1 FROM facilities f
              WHERE f.id = event_row.facility_id
                AND rp.accessibility_needs <@ f.accessibility
            )
            ELSE false
          END
        )
    ), ranked AS (
      SELECT eligible.*,
        row_number() OVER (
          PARTITION BY coalesce(prior_group_id, user_id)
          ORDER BY wants_to_repeat DESC, md5(v_event_id::text || user_id::text), user_id
        ) AS group_position
      FROM eligible
    )
    SELECT user_id, wants_to_repeat, prior_group_id
    FROM ranked
    ORDER BY
      CASE WHEN follow_up_id IS NULL THEN group_position END ASC NULLS LAST,
      wants_to_repeat DESC,
      md5(v_event_id::text || coalesce(prior_group_id::text, user_id::text))
    LIMIT event_row.capacity
  ) AS candidates;

  GET DIAGNOSTICS invitation_count = ROW_COUNT;
  IF invitation_count < event_row.min_participants THEN
    RAISE EXCEPTION 'INSUFFICIENT_INVITEES' USING ERRCODE = 'P0001';
  END IF;

  IF follow_up_id IS NULL THEN
    WITH invite_groups AS (
      SELECT i.user_id,
        (
          SELECT previous.id
          FROM event_rsvps r
          JOIN events previous ON previous.id = r.event_id
            AND previous.building_id = r.building_id
          WHERE r.building_id = i.building_id AND r.user_id = i.user_id
            AND r.status = 'going'
            AND previous.status IN ('published', 'completed')
            AND previous.ends_at < event_row.starts_at
          ORDER BY previous.ends_at DESC, previous.id DESC
          LIMIT 1
        ) AS prior_group_id
      FROM event_invites i
      WHERE i.event_id = v_event_id AND i.building_id = event_row.building_id
    )
    SELECT count(DISTINCT coalesce(prior_group_id, user_id)),
      count(*) FILTER (WHERE prior_group_id IS NOT NULL)
    INTO diverse_group_count, history_count
    FROM invite_groups;
    IF history_count > 0 AND diverse_group_count < 2 THEN
      RAISE EXCEPTION 'INSUFFICIENT_DIVERSE_INVITEES' USING ERRCODE = 'P0001';
    END IF;
  END IF;

  INSERT INTO notifications (
    id, building_id, user_id, event_id, type, title, body, dedupe_key
  )
  SELECT gen_random_uuid(), i.building_id, i.user_id, i.event_id,
    CASE WHEN i.user_id IN (
      SELECT f.user_id FROM event_feedback f
      WHERE f.event_id = follow_up_id AND f.would_meet_again = true
    ) THEN 'recurring'::notification_type ELSE 'invitation'::notification_type END,
    CASE WHEN follow_up_id IS NOT NULL AND i.user_id IN (
      SELECT f.user_id FROM event_feedback f
      WHERE f.event_id = follow_up_id AND f.would_meet_again = true
    ) THEN 'Your group wants to meet again' ELSE 'You’re invited to a neighborhood meetup' END,
    CASE WHEN follow_up_id IS NOT NULL AND i.user_id IN (
      SELECT f.user_id FROM event_feedback f
      WHERE f.event_id = follow_up_id AND f.would_meet_again = true
    ) THEN 'You asked to meet this group again. Review the new plan and accept if this date works for you.'
    ELSE 'A few neighbors with shared interests are planning to meet. Review the details and accept if you can make it.' END,
    'invitation:' || i.event_id::text || ':' || i.user_id::text
  FROM event_invites i WHERE i.event_id = v_event_id
  ON CONFLICT (dedupe_key) DO NOTHING;

  INSERT INTO audit_log (
    id, building_id, actor_type, action, subject_type, subject_id, metadata
  ) VALUES (
    gen_random_uuid(), event_row.building_id, 'agent', 'event.invites_sent',
    'event', v_event_id,
    jsonb_build_object('inviteCount', invitation_count, 'followUp', follow_up_id IS NOT NULL)
  );
  RETURN v_event_id;
END;
$$;

