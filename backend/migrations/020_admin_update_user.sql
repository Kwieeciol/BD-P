-- depends: 019_resolve_report

CREATE FUNCTION admin_update_user(p_user_id INT, p_admin_id INT, p_role TEXT, p_is_active BOOLEAN)
RETURNS TABLE (status TEXT, data JSON)
LANGUAGE plpgsql AS $$
DECLARE
    v_role_id INT;
BEGIN
    IF p_user_id = p_admin_id THEN
        RETURN QUERY SELECT 'self'::text, NULL::json;
        RETURN;
    END IF;

    IF p_role IS NOT NULL THEN
        SELECT ro.id INTO v_role_id
        FROM roles ro
        WHERE ro.name = p_role AND ro.is_active;

        IF NOT FOUND THEN
            RETURN QUERY SELECT 'unknown_role'::text, NULL::json;
            RETURN;
        END IF;
    END IF;

    UPDATE users u
    SET role_id = COALESCE(v_role_id, u.role_id),
        is_active = COALESCE(p_is_active, u.is_active),
        updated_at = now()
    WHERE u.id = p_user_id;

    IF NOT FOUND THEN
        RETURN QUERY SELECT 'not_found'::text, NULL::json;
        RETURN;
    END IF;

    RETURN QUERY
    SELECT 'ok'::text, json_build_object(
        'id', u.id,
        'email', u.email,
        'display_name', u.display_name,
        'role', ro.name,
        'is_active', u.is_active,
        'updated_at', u.updated_at
    )
    FROM users u
    JOIN roles ro ON ro.id = u.role_id
    WHERE u.id = p_user_id;
END;
$$;
