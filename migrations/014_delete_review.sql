-- depends: 013_add_review

CREATE FUNCTION delete_review(p_review_id INT, p_user_id INT)
RETURNS TEXT
LANGUAGE plpgsql AS $$
DECLARE
    v_author_id INT;
    v_is_admin  BOOLEAN;
BEGIN
    SELECT user_id INTO v_author_id
    FROM reviews
    WHERE id = p_review_id AND is_active
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN 'not_found';
    END IF;

    SELECT ro.name = 'admin' INTO v_is_admin
    FROM users u
    JOIN roles ro ON ro.id = u.role_id
    WHERE u.id = p_user_id;

    IF v_author_id <> p_user_id AND NOT COALESCE(v_is_admin, false) THEN
        RETURN 'forbidden';
    END IF;

    UPDATE reviews
    SET is_active = false, updated_at = now()
    WHERE id = p_review_id;

    UPDATE review_scores
    SET is_active = false, updated_at = now()
    WHERE review_id = p_review_id;

    RETURN 'deleted';
END;
$$;
