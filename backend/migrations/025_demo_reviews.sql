-- depends: 024_opole

-- Demo data so rankings, category rankings and badges are visible.
-- Six demo accounts (password for all: demo12345) each review every venue
-- in Wrocław and Opole, so every venue there gets 6 reviews (>= 5 needed).

INSERT INTO users (role_id, email, password_hash, display_name)
SELECT
    (
        SELECT r.id FROM roles AS r
        WHERE r.name = 'user'
    ) AS role_id,
    'demo.' || u.name || '@example.com' AS email,
    '$argon2id$v=19$m=65536,t=3,p=4$6r6Nvg+zHB/bRhZMz4oZKA$+CS+IpGjnyBRSwZZefVsvBshj/nz/NpI92MpIlIYhLE' AS password_hash,
    'demo_' || u.name AS display_name
FROM (
    VALUES ('ania'), ('bartek'), ('celina'), ('darek'), ('ela'), ('filip')
) AS u (name)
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
    u.email LIKE 'demo.%@example.com'
    AND NOT EXISTS (
        SELECT 1 FROM user_profiles AS p
        WHERE p.user_id = u.id
    );

-- Reviews go through sp_add_review, so scores and badges are saved exactly
-- as for a real review. Scores are deterministic: each venue has a base
-- quality, varied a little per category and per reviewer.
DO $$
DECLARE
    u RECORD;
    v RECORD;
    v_base INT;
    v_scores INT[];
    v_review_id INT;
    v_badges INT[];
    v_comments TEXT[] := ARRAY[
        'Sos rewelacyjny, mięso soczyste.',
        'Porcja ogromna, nie dałem rady zjeść całości.',
        NULL,
        'Następnego dnia wszystko w porządku :)',
        'Mogłoby być czyściej, ale smak na plus.',
        'Mięso trochę suche, sos ratuje sytuację.',
        NULL,
        'Najlepszy kebab po imprezie.'
    ];
BEGIN
    FOR u IN
        SELECT id, row_number() OVER (ORDER BY id) AS n
        FROM users
        WHERE email LIKE 'demo.%@example.com'
    LOOP
        FOR v IN
            SELECT ven.id, row_number() OVER (ORDER BY ven.id) AS k
            FROM venues AS ven
            INNER JOIN cities AS c ON ven.city_id = c.id
            WHERE c.name IN ('Wrocław', 'Opole') AND ven.is_active
        LOOP
            CONTINUE WHEN EXISTS (
                SELECT 1 FROM reviews AS r WHERE r.user_id = u.id AND r.venue_id = v.id
            );

            v_base := 2 + (v.k * 7) % 4;  -- 2..5, differs between venues
            SELECT array_agg(
                LEAST(5, GREATEST(1, v_base + ((v.k + cat * 3 + u.n * 2) % 3) - 1))
                ORDER BY cat
            )
            INTO v_scores
            FROM generate_series(1, 5) AS cat;

            v_review_id := NULL;
            v_badges := NULL;
            CALL sp_add_review(
                u.id::int,
                v.id::int,
                v_comments[1 + ((u.n + v.k) % array_length(v_comments, 1))::int],
                v_scores,
                v_review_id,
                v_badges
            );
        END LOOP;
    END LOOP;
END;
$$;
