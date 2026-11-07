-- depends: 006_opening_hours

CREATE FUNCTION distance_m(lat1 float8, lng1 float8, lat2 float8, lng2 float8)
RETURNS int
LANGUAGE sql IMMUTABLE
AS $$
    SELECT ROUND(6371000 * 2 * ASIN(SQRT(
        POWER(SIN(RADIANS(lat2 - lat1) / 2), 2) +
        COS(RADIANS(lat1)) * COS(RADIANS(lat2)) *
        POWER(SIN(RADIANS(lng2 - lng1) / 2), 2)
    )))::int;
$$;

CREATE FUNCTION venues_open_at(p_at timestamptz)
RETURNS TABLE (venue_id int, close_time time, closes_after_midnight boolean)
LANGUAGE sql STABLE
AS $$
    WITH now_ AS (
        SELECT EXTRACT(DOW FROM local_ts)::int AS dow, local_ts::time AS t
        FROM (SELECT p_at AT TIME ZONE 'Europe/Warsaw' AS local_ts) x
    )
    SELECT DISTINCT ON (oh.venue_id)
           oh.venue_id, oh.close_time, oh.open_time > oh.close_time
    FROM opening_hours oh, now_ n
    WHERE oh.is_active AND (
           (oh.day_of_week = n.dow AND oh.open_time < oh.close_time
              AND n.t >= oh.open_time AND n.t < oh.close_time)
        OR (oh.day_of_week = n.dow AND oh.open_time > oh.close_time
              AND n.t >= oh.open_time)
        OR (oh.day_of_week = (n.dow + 6) % 7 AND oh.open_time > oh.close_time
              AND n.t < oh.close_time))
    ORDER BY oh.venue_id;
$$;
