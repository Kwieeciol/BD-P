DELETE FROM review_scores
WHERE review_id IN (
    SELECT r.id FROM reviews AS r
    INNER JOIN users AS u ON r.user_id = u.id
    WHERE u.email LIKE 'demo.%@example.com'
);

DELETE FROM reports
WHERE
    review_id IN (
        SELECT r.id FROM reviews AS r
        INNER JOIN users AS u ON r.user_id = u.id
        WHERE u.email LIKE 'demo.%@example.com'
    )
    OR reporter_id IN (
        SELECT u.id FROM users AS u
        WHERE u.email LIKE 'demo.%@example.com'
    );

DELETE FROM reviews
WHERE user_id IN (
    SELECT u.id FROM users AS u
    WHERE u.email LIKE 'demo.%@example.com'
);

DELETE FROM user_badges
WHERE user_id IN (
    SELECT u.id FROM users AS u
    WHERE u.email LIKE 'demo.%@example.com'
);

DELETE FROM user_profiles
WHERE user_id IN (
    SELECT u.id FROM users AS u
    WHERE u.email LIKE 'demo.%@example.com'
);

DELETE FROM users
WHERE email LIKE 'demo.%@example.com';
