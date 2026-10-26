-- depends: 014_delete_review

CREATE FUNCTION set_opening_hours(
    p_venue_id INT,
    p_user_id INT,
    p_days SMALLINT [],
    p_open_times TIME [],
    p_close_times TIME []
)
RETURNS TABLE (status TEXT, data JSON)
LANGUAGE plpgsql AS $$
DECLARE
    v_venue_active BOOLEAN;
    v_allowed      BOOLEAN;
BEGIN
    SELECT v.is_active INTO v_venue_active
    FROM venues v
    WHERE v.id = p_venue_id
    FOR UPDATE;

    IF NOT FOUND OR NOT v_venue_active THEN
        RETURN QUERY SELECT 'not_found'::text, NULL::json;
        RETURN;
    END IF;

    SELECT EXISTS (SELECT 1 FROM venue_owners vo
                   WHERE vo.venue_id = p_venue_id AND vo.user_id = p_user_id AND vo.is_active)
        OR EXISTS (SELECT 1 FROM users u JOIN roles ro ON ro.id = u.role_id
                   WHERE u.id = p_user_id AND ro.name = 'admin')
    INTO v_allowed;

    IF NOT v_allowed THEN
        RETURN QUERY SELECT 'forbidden'::text, NULL::json;
        RETURN;
    END IF;

    INSERT INTO opening_hours (venue_id, day_of_week, open_time, close_time)
    SELECT p_venue_id, d.day, d.open_time, d.close_time
    FROM unnest(p_days, p_open_times, p_close_times) AS d(day, open_time, close_time)
    ON CONFLICT (venue_id, day_of_week) DO UPDATE
    SET open_time  = EXCLUDED.open_time,
        close_time = EXCLUDED.close_time,
        is_active  = true,
        updated_at = now();

    UPDATE opening_hours oh
    SET is_active = false, updated_at = now()
    WHERE oh.venue_id = p_venue_id AND oh.is_active
      AND NOT (oh.day_of_week = ANY(p_days));

    RETURN QUERY
    SELECT 'ok'::text, json_build_object(
        'venue_id', p_venue_id,
        'opening_hours', COALESCE(json_agg(json_build_object(
            'day_of_week', oh.day_of_week,
            'open_time',   to_char(oh.open_time, 'HH24:MI'),
            'close_time',  to_char(oh.close_time, 'HH24:MI')
        ) ORDER BY oh.day_of_week), '[]'::json),
        'updated_at', now()
    )
    FROM opening_hours oh
    WHERE oh.venue_id = p_venue_id AND oh.is_active;
END;
$$;
