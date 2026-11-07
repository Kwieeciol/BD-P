-- depends: 002_roles

INSERT INTO cities (name, voivodeship) VALUES
('Wrocław', 'dolnośląskie'),
('Kraków', 'małopolskie'),
('Katowice', 'śląskie'),
('Warszawa', 'mazowieckie'),
('Poznań', 'wielkopolskie'),
('Gdańsk', 'pomorskie')
ON CONFLICT (name, voivodeship) DO NOTHING;
