-- depends: 005_views

INSERT INTO opening_hours (venue_id, day_of_week, open_time, close_time)
SELECT
    v.id,
    d.day,
    h.open_time::time,
    h.close_time::time
FROM (
    VALUES
    ('Złoty Rożen', '11:00', '04:00'),
    ('Nocny Kebab 24h', '10:00', '06:00'),
    ('Sos i Mięso', '10:00', '22:00'),
    ('Anatolia Grill', '12:00', '01:00'),
    ('Rollo Bros', '11:00', '23:00'),
    ('Kebab pod Sukiennicami', '11:00', '03:00'),
    ('Kazimierz Kebab', '12:00', '02:00'),
    ('Turecki Zakątek', '10:00', '21:00'),
    ('Mariacka Grill', '12:00', '04:00'),
    ('Śląski Rożen', '10:00', '22:00'),
    ('Kebab Nowy Świat', '11:00', '05:00'),
    ('Centrum Döner', '10:00', '23:00'),
    ('Koziołek Kebab', '11:00', '02:00'),
    ('Półwiejska Grill', '10:00', '22:00'),
    ('Długi Rożen', '12:00', '00:00')
) AS h (name, open_time, close_time)
INNER JOIN venues AS v ON h.name = v.name
CROSS JOIN generate_series(0, 6) AS d (day)
WHERE NOT (h.name = 'Sos i Mięso' AND d.day = 0);
