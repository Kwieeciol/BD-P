-- depends: 003_cities

INSERT INTO venues (city_id, name, address, latitude, longitude)
SELECT
    c.id,
    v.name,
    v.address,
    v.lat,
    v.lng
FROM (
    VALUES
    ('Wrocław', 'Złoty Rożen', 'Rynek 12', 51.110200, 17.031500),
    ('Wrocław', 'Nocny Kebab 24h', 'ul. Kuźnicza 10', 51.112400, 17.034100),
    ('Wrocław', 'Sos i Mięso', 'ul. Świdnicka 8', 51.106000, 17.031000),
    ('Wrocław', 'Anatolia Grill', 'pl. Grunwaldzki 5', 51.111500, 17.060000),
    ('Wrocław', 'Rollo Bros', 'ul. Legnicka 40', 51.118000, 17.001000),
    ('Kraków', 'Kebab pod Sukiennicami', 'Rynek Główny 30', 50.061700, 19.937300),
    ('Kraków', 'Kazimierz Kebab', 'ul. Józefa 15', 50.051000, 19.945000),
    ('Kraków', 'Turecki Zakątek', 'ul. Karmelicka 22', 50.066000, 19.931000),
    ('Katowice', 'Mariacka Grill', 'ul. Mariacka 7', 50.259000, 19.022000),
    ('Katowice', 'Śląski Rożen', 'ul. 3 Maja 18', 50.259500, 19.018000),
    ('Warszawa', 'Kebab Nowy Świat', 'ul. Nowy Świat 41', 52.233000, 21.019000),
    ('Warszawa', 'Centrum Döner', 'ul. Marszałkowska 99', 52.229000, 21.012000),
    ('Poznań', 'Koziołek Kebab', 'Stary Rynek 60', 52.408300, 16.933500),
    ('Poznań', 'Półwiejska Grill', 'ul. Półwiejska 14', 52.402000, 16.927000),
    ('Gdańsk', 'Długi Rożen', 'ul. Długa 50', 54.349000, 18.650000)
) AS v (city, name, address, lat, lng)
INNER JOIN cities AS c ON v.city = c.name;
