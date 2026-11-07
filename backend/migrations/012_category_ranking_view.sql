-- depends: 011_ranking_view

CREATE VIEW v_category_ranking AS
WITH scored AS (
    SELECT
        v.city_id,
        rc.id AS category_id,
        v.id AS venue_id,
        v.name,
        v.address,
        ROUND(AVG(rs.score), 1) AS category_average,
        SCORE_INDEX(AVG(rs.score)) AS category_index,
        COUNT(*) AS review_count
    FROM venues AS v
    INNER JOIN reviews AS r ON v.id = r.venue_id
    INNER JOIN review_scores AS rs ON r.id = rs.review_id
    INNER JOIN rating_categories AS rc ON rs.category_id = rc.id
    WHERE v.is_active AND r.is_active AND r.status = 'visible'
    GROUP BY v.city_id, rc.id, v.id, v.name, v.address
    HAVING COUNT(*) >= 5
)

SELECT
    *,
    RANK() OVER (PARTITION BY city_id, category_id ORDER BY category_average DESC) AS rank
FROM scored;
