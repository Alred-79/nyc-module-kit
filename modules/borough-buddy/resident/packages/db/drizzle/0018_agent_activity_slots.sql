CREATE FUNCTION public.get_agent_activity_slots(p_building_id uuid)
RETURNS TABLE(interest text, weekday integer, start_minute integer, duration_minutes integer, supporters integer)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public
AS $$
  SELECT ri.interest, aw.weekday, candidate.minute, duration.minutes, count(DISTINCT rp.user_id)::integer
  FROM building_settings settings
  JOIN resident_profiles rp USING (building_id)
  JOIN memberships m USING (building_id, user_id)
  JOIN resident_interests ri USING (building_id, user_id)
  JOIN availability_windows aw USING (building_id, user_id)
  CROSS JOIN generate_series(540, 1200, 30) AS candidate(minute)
  CROSS JOIN (VALUES (60), (75), (90)) AS duration(minutes)
  WHERE settings.building_id = p_building_id
    AND settings.building_id = NULLIF(current_setting('app.building_id', true), '')::uuid
    AND settings.agent_enabled
    AND m.active AND rp.opted_in_to_planning AND rp.adult_confirmed_at IS NOT NULL
    AND rp.max_group_size >= settings.min_group_size
    AND aw.start_minute <= candidate.minute
    AND aw.end_minute >= candidate.minute + duration.minutes
  GROUP BY ri.interest, aw.weekday, candidate.minute, duration.minutes, settings.min_group_size
  HAVING count(DISTINCT rp.user_id) >= settings.min_group_size
  ORDER BY ri.interest, aw.weekday, candidate.minute, duration.minutes;
$$;

REVOKE ALL ON FUNCTION public.get_agent_activity_slots(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.get_agent_activity_slots(uuid) TO borough_agent;
