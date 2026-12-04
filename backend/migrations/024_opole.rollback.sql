DELETE FROM menu_items
WHERE venue_id IN (
    SELECT v.id FROM venues AS v
    INNER JOIN cities AS c ON v.city_id = c.id
    WHERE c.name = 'Opole' AND c.voivodeship = 'opolskie'
);

DELETE FROM opening_hours
WHERE venue_id IN (
    SELECT v.id FROM venues AS v
    INNER JOIN cities AS c ON v.city_id = c.id
    WHERE c.name = 'Opole' AND c.voivodeship = 'opolskie'
);

DELETE FROM venues
WHERE name IN (
    'Opolski Rożen', 'Kebab na Krakowskiej', 'Ozimska Grill',
    'Piastowski Döner', 'Nocny Kebab Opole'
);

DELETE FROM cities
WHERE (name, voivodeship) IN (('Opole', 'opolskie'));
