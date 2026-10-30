-- depends: 021_admin_add_venue

CREATE FUNCTION admin_add_venue_owner(p_user_id INT, p_venue_id INT)
RETURNS TABLE (status TEXT, data JSON)
LANGUAGE plpgsql AS $$
DECLARE
    v_link_id      INT;
    v_role_changed BOOLEAN := false;
BEGIN
    IF NOT EXISTS (SELECT 1 FROM users u WHERE u.id = p_user_id AND u.is_active) THEN
        RETURN QUERY SELECT 'user_not_found'::text, NULL::json;
        RETURN;
    END IF;

    IF NOT EXISTS (SELECT 1 FROM venues v WHERE v.id = p_venue_id AND v.is_active) THEN
        RETURN QUERY SELECT 'venue_not_found'::text, NULL::json;
        RETURN;
    END IF;

    INSERT INTO venue_owners AS vo (user_id, venue_id)
    VALUES (p_user_id, p_venue_id)
    ON CONFLICT (user_id, venue_id) DO UPDATE
    SET is_active = true, updated_at = now()
    WHERE NOT vo.is_active
    RETURNING vo.id INTO v_link_id;

    IF v_link_id IS NULL THEN
        RETURN QUERY SELECT 'owner_exists'::text, NULL::json;
        RETURN;
    END IF;

    UPDATE users u
    SET role_id = (SELECT ro.id FROM roles ro WHERE ro.name = 'owner'),
        updated_at = now()
    WHERE u.id = p_user_id
      AND u.role_id = (SELECT ro.id FROM roles ro WHERE ro.name = 'user');
    v_role_changed := FOUND;

    RETURN QUERY
    SELECT 'ok'::text, json_build_object(
        'id', vo.id,
        'user', json_build_object('id', u.id, 'display_name', u.display_name, 'role', ro.name),
        'venue', json_build_object('id', v.id, 'name', v.name),
        'role_changed', v_role_changed,
        'created_at', vo.created_at
    )
    FROM venue_owners vo
    JOIN users u   ON u.id = vo.user_id
    JOIN roles ro  ON ro.id = u.role_id
    JOIN venues v  ON v.id = vo.venue_id
    WHERE vo.id = v_link_id;
END;
$$;
