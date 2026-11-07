-- depends: 012_category_ranking_view

INSERT INTO badges (name, description, required_reviews) VALUES
('Debiutant', 'Pierwsza recenzja', 1),
('Smakosz', '3 recenzje', 3),
('Krytyk', '10 recenzji', 10)
ON CONFLICT (name) DO NOTHING;

CREATE PROCEDURE sp_add_review(
    p_user_id INT,
    p_venue_id INT,
    p_comment TEXT,
    p_scores INT [],
    INOUT p_review_id INT DEFAULT NULL,
    INOUT p_new_badges INT [] DEFAULT NULL
)
LANGUAGE plpgsql AS $$
BEGIN
    IF array_length(p_scores, 1) IS DISTINCT FROM 5 THEN
        RAISE EXCEPTION 'Wymagane jest 5 ocen';
    END IF;

    INSERT INTO reviews (user_id, venue_id, comment)
    VALUES (p_user_id, p_venue_id, p_comment)
    RETURNING id INTO p_review_id;

    INSERT INTO review_scores (review_id, category_id, score)
    SELECT p_review_id, c.id, p_scores[c.id]
    FROM rating_categories c;

    WITH awarded AS (
        INSERT INTO user_badges (user_id, badge_id)
        SELECT p_user_id, b.id
        FROM badges b
        WHERE b.is_active
          AND b.required_reviews <= (SELECT COUNT(*) FROM reviews
                                     WHERE user_id = p_user_id AND is_active)
        ON CONFLICT (user_id, badge_id) DO NOTHING
        RETURNING badge_id
    )
    SELECT COALESCE(array_agg(badge_id), '{}') INTO p_new_badges FROM awarded;
END;
$$;
