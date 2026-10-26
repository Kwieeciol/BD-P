-- depends: 015_set_opening_hours

CREATE FUNCTION venue_access(p_venue_id INT, p_user_id INT)
RETURNS TEXT
LANGUAGE sql STABLE
AS $$
    SELECT CASE
        WHEN v.id IS NULL OR NOT v.is_active THEN 'not_found'
        WHEN EXISTS (SELECT 1 FROM venue_owners vo
                     WHERE vo.venue_id = v.id AND vo.user_id = p_user_id AND vo.is_active)
          OR EXISTS (SELECT 1 FROM users u JOIN roles ro ON ro.id = u.role_id
                     WHERE u.id = p_user_id AND ro.name = 'admin')
            THEN 'ok'
        ELSE 'forbidden'
    END
    FROM (SELECT p_venue_id AS wanted) w
    LEFT JOIN venues v ON v.id = w.wanted;
$$;

CREATE FUNCTION add_menu_item(p_venue_id INT, p_user_id INT, p_name TEXT, p_price NUMERIC)
RETURNS TABLE (status TEXT, data JSON)
LANGUAGE plpgsql AS $$
DECLARE
    v_access TEXT := venue_access(p_venue_id, p_user_id);
BEGIN
    IF v_access <> 'ok' THEN
        RETURN QUERY SELECT v_access, NULL::json;
        RETURN;
    END IF;

    RETURN QUERY
    WITH inserted AS (
        INSERT INTO menu_items (venue_id, name, price)
        VALUES (p_venue_id, p_name, p_price)
        RETURNING *
    )
    SELECT 'ok'::text, json_build_object(
        'id',         i.id,
        'venue_id',   i.venue_id,
        'name',       i.name,
        'price',      i.price::text,
        'created_at', i.created_at,
        'updated_at', i.updated_at
    )
    FROM inserted i;
END;
$$;
