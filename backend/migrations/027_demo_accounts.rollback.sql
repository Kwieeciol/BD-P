DELETE FROM venue_owners
WHERE user_id IN (
    SELECT u.id FROM users AS u
    WHERE u.email IN ('demo.admin@example.com', 'demo.wlasciciel@example.com')
);

DELETE FROM user_profiles
WHERE user_id IN (
    SELECT u.id FROM users AS u
    WHERE u.email IN ('demo.admin@example.com', 'demo.wlasciciel@example.com')
);

DELETE FROM users
WHERE email IN ('demo.admin@example.com', 'demo.wlasciciel@example.com');
