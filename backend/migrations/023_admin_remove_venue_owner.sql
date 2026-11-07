-- depends: 022_admin_add_venue_owner

CREATE FUNCTION admin_remove_venue_owner(p_link_id INT)
RETURNS TEXT
LANGUAGE plpgsql AS $$
DECLARE
    v_user_id INT;
BEGIN
    UPDATE venue_owners vo
    SET is_active = false, updated_at = now()
    WHERE vo.id = p_link_id AND vo.is_active
    RETURNING vo.user_id INTO v_user_id;

    IF NOT FOUND THEN
        RETURN 'not_found';
    END IF;

    UPDATE users u
    SET role_id = (SELECT ro.id FROM roles ro WHERE ro.name = 'user'),
        updated_at = now()
    WHERE u.id = v_user_id
      AND u.role_id = (SELECT ro.id FROM roles ro WHERE ro.name = 'owner')
      AND NOT EXISTS (SELECT 1 FROM venue_owners vo
                      WHERE vo.user_id = v_user_id AND vo.is_active);

    IF FOUND THEN
        RETURN 'removed_role_reset';
    END IF;
    RETURN 'removed';
END;
$$;
