-- depends: 026_indexes

CREATE FUNCTION admin_set_venue_active(p_venue_id INT, p_is_active BOOLEAN)
RETURNS JSON
LANGUAGE sql AS $$
    UPDATE venues v
    SET is_active = p_is_active, updated_at = now()
    FROM cities c
    WHERE v.id = p_venue_id AND c.id = v.city_id
    RETURNING json_build_object(
        'id', v.id,
        'name', v.name,
        'city', json_build_object('id', c.id, 'name', c.name),
        'is_active', v.is_active,
        'updated_at', v.updated_at
    );
$$;
