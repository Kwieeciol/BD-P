-- depends: 016_menu_items_functions

CREATE FUNCTION update_menu_item(
    p_venue_id INT,
    p_user_id INT,
    p_item_id INT,
    p_name TEXT,
    p_price NUMERIC
)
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
    WITH updated AS (
        UPDATE menu_items m
        SET name       = COALESCE(p_name, m.name),
            price      = COALESCE(p_price, m.price),
            updated_at = now()
        WHERE m.id = p_item_id AND m.venue_id = p_venue_id AND m.is_active
        RETURNING m.*
    )
    SELECT 'ok'::text, json_build_object(
        'id',         u.id,
        'venue_id',   u.venue_id,
        'name',       u.name,
        'price',      u.price::text,
        'created_at', u.created_at,
        'updated_at', u.updated_at
    )
    FROM updated u;

    IF NOT FOUND THEN
        RETURN QUERY SELECT 'item_not_found'::text, NULL::json;
    END IF;
END;
$$;
