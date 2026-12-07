-- depends: 025_demo_reviews

INSERT INTO users (role_id, email, password_hash, display_name)
SELECT
    (
        SELECT r.id FROM roles AS r
        WHERE r.name = a.role
    ) AS role_id,
    'demo.' || a.name || '@example.com' AS email,
    '$argon2id$v=19$m=65536,t=3,p=4$6r6Nvg+zHB/bRhZMz4oZKA$+CS+IpGjnyBRSwZZefVsvBshj/nz/NpI92MpIlIYhLE' AS password_hash,
    'demo_' || a.name AS display_name
FROM (
    VALUES ('admin', 'admin'), ('wlasciciel', 'owner')
) AS a (name, role)
ON CONFLICT DO NOTHING;

INSERT INTO user_profiles (user_id, home_city_id)
SELECT
    u.id,
    (
        SELECT c.id FROM cities AS c
        WHERE c.name = 'Opole' AND c.voivodeship = 'opolskie'
    ) AS home_city_id
FROM users AS u
WHERE
    u.email IN ('demo.admin@example.com', 'demo.wlasciciel@example.com')
    AND NOT EXISTS (
        SELECT 1 FROM user_profiles AS p
        WHERE p.user_id = u.id
    );

INSERT INTO venue_owners (user_id, venue_id)
SELECT
    u.id AS user_id,
    v.id AS venue_id
FROM users AS u
CROSS JOIN venues AS v
INNER JOIN cities AS c ON v.city_id = c.id
WHERE
    u.email = 'demo.wlasciciel@example.com'
    AND v.name = 'Piastowski Döner'
    AND c.name = 'Opole';
