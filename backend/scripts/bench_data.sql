INSERT INTO users (role_id, email, password_hash, display_name)
SELECT
    (
        SELECT r.id FROM roles AS r
        WHERE r.name = 'user'
    ) AS role_id,
    'bench' || g || '@example.com' AS email,
    'x' AS password_hash,
    'bench_' || g AS display_name
FROM generate_series(1, 5000) AS g;

INSERT INTO venues (city_id, name, address, latitude, longitude)
SELECT
    (
        SELECT c.id FROM cities AS c
        WHERE c.name = 'Wrocław'
    ) AS city_id,
    'Kebab ' || g AS name,
    'Ulica ' || g AS address,
    51.11 + ((g * 37) % 1000 - 500) / 10000.0 AS latitude,
    17.03 + ((g * 53) % 1000 - 500) / 10000.0 AS longitude
FROM generate_series(1, 500) AS g;

INSERT INTO venues (city_id, name, address, latitude, longitude)
WITH c AS (
    SELECT
        cities.id,
        row_number() OVER (ORDER BY cities.id) - 1 AS n,
        count(*) OVER () AS total
    FROM cities
    WHERE cities.name <> 'Wrocław'
)

SELECT
    c.id AS city_id,
    'Kebab ' || g AS name,
    'Ulica ' || g AS address,
    52.0 + (g % 100) / 1000.0 AS latitude,
    19.0 + (g % 100) / 1000.0 AS longitude
FROM generate_series(1, 1500) AS g
INNER JOIN c ON g % c.total = c.n;

INSERT INTO opening_hours (venue_id, day_of_week, open_time, close_time)
SELECT
    v.id AS venue_id,
    d AS day_of_week,
    '10:00'::time AS open_time,
    (CASE WHEN v.id % 3 = 0 THEN '03:00' ELSE '22:00' END)::time AS close_time
FROM venues AS v
CROSS JOIN generate_series(0, 6) AS d
ON CONFLICT DO NOTHING;

INSERT INTO menu_items (venue_id, name, price)
SELECT
    v.id AS venue_id,
    'Pozycja ' || g AS name,
    10 + g * 2.5 AS price
FROM venues AS v
CROSS JOIN generate_series(1, 10) AS g;

INSERT INTO reviews (user_id, venue_id, comment)
SELECT
    u.id AS user_id,
    v.id AS venue_id,
    'Opinia ' || k AS comment
FROM venues AS v
CROSS JOIN generate_series(0, 12) AS k
INNER JOIN users AS u
    ON u.email = 'bench' || ((v.id * 7 + k * 389) % 5000 + 1) || '@example.com'
WHERE k < 12 OR v.id % 2 = 0
ON CONFLICT DO NOTHING;

INSERT INTO review_scores (review_id, category_id, score)
SELECT
    r.id AS review_id,
    c.id AS category_id,
    1 + (r.id + c.id * 3) % 5 AS score
FROM reviews AS r
CROSS JOIN rating_categories AS c;

INSERT INTO reports (review_id, reporter_id, reason)
SELECT
    r.id AS review_id,
    (r.user_id % 5000) + 1 AS reporter_id,
    'Spam, reklama innego lokalu' AS reason
FROM reviews AS r
WHERE r.user_id % 5000 + 1 IN (SELECT u.id FROM users AS u)
ORDER BY r.id
LIMIT 1000;

ANALYZE;
