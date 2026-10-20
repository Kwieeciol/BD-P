DELETE FROM cities
WHERE (name, voivodeship) IN (
    ('Wrocław', 'dolnośląskie'),
    ('Kraków', 'małopolskie'),
    ('Katowice', 'śląskie'),
    ('Warszawa', 'mazowieckie'),
    ('Poznań', 'wielkopolskie'),
    ('Gdańsk', 'pomorskie')
);
