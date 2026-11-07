-- depends: 008_rating_categories

INSERT INTO menu_items (venue_id, name, price)
SELECT
    v.id,
    m.name,
    m.price
FROM (
    VALUES
    ('Złoty Rożen', 'Kebab w bułce', 24.00),
    ('Złoty Rożen', 'Kebab box duży', 32.00),
    ('Złoty Rożen', 'Rollo', 27.00),
    ('Nocny Kebab 24h', 'Kebab w bułce', 22.00),
    ('Nocny Kebab 24h', 'Kebab talerz', 35.00),
    ('Mariacka Grill', 'Kebab w bułce', 23.00),
    ('Kebab Nowy Świat', 'Kebab box XXL', 38.50)
) AS m (venue_name, name, price)
INNER JOIN venues AS v ON m.venue_name = v.name;
