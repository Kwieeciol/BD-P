-- depends: 017_update_menu_item

CREATE FUNCTION delete_menu_item(p_venue_id INT, p_user_id INT, p_item_id INT)
RETURNS TEXT
LANGUAGE plpgsql AS $$
DECLARE
    v_access TEXT := venue_access(p_venue_id, p_user_id);
BEGIN
    IF v_access <> 'ok' THEN
        RETURN v_access;
    END IF;

    UPDATE menu_items
    SET is_active = false, updated_at = now()
    WHERE id = p_item_id AND venue_id = p_venue_id AND is_active;

    IF NOT FOUND THEN
        RETURN 'item_not_found';
    END IF;

    RETURN 'deleted';
END;
$$;
