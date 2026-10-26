-- depends: 010_score_function

CREATE VIEW v_city_ranking AS
SELECT
    s.city_id,
    s.venue_id,
    v.name,
    v.address,
    s.review_count,
    s.review_count >= 5 AS has_enough_reviews,
    CASE WHEN s.review_count >= 5 THEN s.kebab_index ELSE 0 END AS kebab_index,
    RANK() OVER (
        PARTITION BY s.city_id
        ORDER BY
            s.review_count >= 5 DESC,
            CASE WHEN s.review_count >= 5 THEN s.kebab_index ELSE 0 END DESC
    ) AS rank
FROM v_venue_scores AS s
INNER JOIN venues AS v ON s.venue_id = v.id;
