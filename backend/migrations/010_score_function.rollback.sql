DROP VIEW v_venue_scores;
CREATE VIEW v_venue_scores AS
SELECT
    v.id AS venue_id,
    v.name,
    v.city_id,
    COUNT(DISTINCT r.id) AS review_count,
    ROUND(AVG(rs.score), 2) AS avg_score,
    ROUND((AVG(rs.score) - 1) / 4 * 100) AS kebab_index
FROM venues AS v
LEFT JOIN reviews AS r
    ON v.id = r.venue_id AND r.status = 'visible' AND r.is_active
LEFT JOIN review_scores AS rs ON r.id = rs.review_id
WHERE v.is_active
GROUP BY v.id, v.name, v.city_id;

DROP FUNCTION score_index(numeric);
