-- depends: 023_admin_remove_venue_owner

INSERT INTO cities (name, voivodeship) VALUES
('Opole', 'opolskie')
ON CONFLICT (name, voivodeship) DO NOTHING;

INSERT INTO venues (city_id, name, address, latitude, longitude)
SELECT
    c.id,
    v.name,
    v.address,
    v.lat,
    v.lng
FROM (
    VALUES
    ('Opolski Rożen', 'Rynek 15', 50.668400, 17.922700),
    ('Kebab na Krakowskiej', 'ul. Krakowska 30', 50.666800, 17.925500),
    ('Ozimska Grill', 'ul. Ozimska 12', 50.667000, 17.929000),
    ('Piastowski Döner', 'ul. Książąt Opolskich 20', 50.663000, 17.928500),
    ('Nocny Kebab Opole', 'ul. Damrota 4', 50.665500, 17.932000)
) AS v (name, address, lat, lng)
INNER JOIN cities AS c ON c.name = 'Opole' AND c.voivodeship = 'opolskie';

INSERT INTO opening_hours (venue_id, day_of_week, open_time, close_time)
SELECT
    v.id,
    d.day,
    h.open_time::time,
    h.close_time::time
FROM (
    VALUES
    ('Opolski Rożen', '11:00', '03:00'),
    ('Kebab na Krakowskiej', '10:00', '22:00'),
    ('Ozimska Grill', '12:00', '01:00'),
    ('Piastowski Döner', '10:00', '21:00'),
    ('Nocny Kebab Opole', '18:00', '06:00')
) AS h (name, open_time, close_time)
INNER JOIN venues AS v ON h.name = v.name
CROSS JOIN generate_series(0, 6) AS d (day)
-- Piastowski Döner is closed on Sundays (0 = niedziela).
WHERE NOT (h.name = 'Piastowski Döner' AND d.day = 0);

INSERT INTO menu_items (venue_id, name, price)
SELECT
    v.id,
    m.name,
    m.price
FROM (
    VALUES
    ('Opolski Rożen', 'Kebab w bułce', 23.00),
    ('Opolski Rożen', 'Kebab talerz', 33.00),
    ('Opolski Rożen', 'Frytki', 10.00),
    ('Kebab na Krakowskiej', 'Kebab w tortilli', 25.00),
    ('Kebab na Krakowskiej', 'Kebab box', 28.00),
    ('Ozimska Grill', 'Kebab w bułce', 22.00),
    ('Ozimska Grill', 'Falafel w tortilli', 24.00),
    ('Ozimska Grill', 'Ayran', 7.00),
    ('Piastowski Döner', 'Döner kebab', 26.00),
    ('Piastowski Döner', 'Lahmacun', 21.00),
    ('Nocny Kebab Opole', 'Kebab box duży', 31.00),
    ('Nocny Kebab Opole', 'Kebab w tortilli XXL', 34.00)
) AS m (venue, name, price)
INNER JOIN venues AS v ON m.venue = v.name;
