DELETE FROM menu_items mi
USING venues v
WHERE
    mi.venue_id = v.id
    AND (v.name, mi.name) IN (
        ('Złoty Rożen', 'Kebab w bułce'),
        ('Złoty Rożen', 'Kebab box duży'),
        ('Złoty Rożen', 'Rollo'),
        ('Nocny Kebab 24h', 'Kebab w bułce'),
        ('Nocny Kebab 24h', 'Kebab talerz'),
        ('Mariacka Grill', 'Kebab w bułce'),
        ('Kebab Nowy Świat', 'Kebab box XXL')
    );
