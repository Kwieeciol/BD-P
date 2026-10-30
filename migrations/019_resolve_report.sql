-- depends: 018_delete_menu_item

CREATE FUNCTION resolve_report(p_report_id INT, p_admin_id INT, p_decision TEXT)
RETURNS TABLE (status TEXT, data JSON)
LANGUAGE plpgsql AS $$
DECLARE
    v_report    reports%ROWTYPE;
    v_also_ids  INT[] := '{}';
BEGIN
    IF p_decision NOT IN ('accepted', 'rejected') THEN
        RAISE EXCEPTION 'Decision must be accepted or rejected';
    END IF;

    SELECT * INTO v_report
    FROM reports rp
    WHERE rp.id = p_report_id AND rp.is_active
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN QUERY SELECT 'not_found'::text, NULL::json;
        RETURN;
    END IF;

    IF v_report.status <> 'pending' THEN
        RETURN QUERY SELECT 'already_resolved'::text,
            json_build_object('status', v_report.status, 'resolved_at', v_report.resolved_at);
        RETURN;
    END IF;

    UPDATE reports rp
    SET status = p_decision, resolved_by = p_admin_id, resolved_at = now(), updated_at = now()
    WHERE rp.id = p_report_id;

    IF p_decision = 'accepted' THEN
        UPDATE reviews rv
        SET status = 'hidden', updated_at = now()
        WHERE rv.id = v_report.review_id;

        WITH closed AS (
            UPDATE reports rp
            SET status = 'accepted', resolved_by = p_admin_id, resolved_at = now(), updated_at = now()
            WHERE rp.review_id = v_report.review_id AND rp.status = 'pending' AND rp.is_active
            RETURNING rp.id
        )
        SELECT COALESCE(array_agg(c.id ORDER BY c.id), '{}') INTO v_also_ids FROM closed c;
    END IF;

    RETURN QUERY
    SELECT 'ok'::text, json_build_object(
        'report', json_build_object(
            'id',          p.id,
            'status',      p.status,
            'resolved_by', json_build_object('id', u.id, 'display_name', u.display_name),
            'resolved_at', p.resolved_at
        ),
        'review', json_build_object('id', r.id, 'status', r.status),
        'also_resolved_report_ids', to_json(v_also_ids)
    )
    FROM reports p
    JOIN reviews r ON r.id = p.review_id
    JOIN users u   ON u.id = p.resolved_by
    WHERE p.id = p_report_id;
END;
$$;
