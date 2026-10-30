-- depends: 020_admin_update_user

CREATE FUNCTION admin_add_venue(
    p_city_id INT,
    p_name TEXT,
    p_address TEXT,
    p_latitude NUMERIC,
    p_longitude NUMERIC
)
RETURNS TABLE (status TEXT, data JSON)
LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM cities c WHERE c.id = p_city_id AND c.is_active) THEN
        RETURN QUERY SELECT 'city_not_found'::text, NULL::json;
        RETURN;
    END IF;

    RETURN QUERY
    WITH inserted AS (
        INSERT INTO venues (city_id, name, address, latitude, longitude)
        VALUES (p_city_id, p_name, p_address, p_latitude, p_longitude)
        RETURNING *
    )
    SELECT 'ok'::text, json_build_object(
        'id', i.id,
        'city', json_build_object('id', c.id, 'name', c.name),
        'name', i.name,
        'address', i.address,
        'latitude', i.latitude,
        'longitude', i.longitude,
        'kebab_index', 0,
        'review_count', 0,
        'has_enough_reviews', false,
        'created_at', i.created_at
    )
    FROM inserted i
    JOIN cities c ON c.id = i.city_id;
END;
$$;
