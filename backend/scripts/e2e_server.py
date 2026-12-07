from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import psycopg
from dotenv import dotenv_values

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

env = dotenv_values(ROOT / '.env')
url = urlsplit(env.get('DATABASE_URL') or os.environ['DATABASE_URL'])
E2E_DB = url.path.lstrip('/') + '_e2e'
E2E_URL = urlunsplit(url._replace(path='/' + E2E_DB))
SERVER_URL = urlunsplit(url._replace(path='/postgres'))
PORT = int(os.environ.get('E2E_API_PORT', 8010))

os.environ['DATABASE_URL'] = E2E_URL
os.environ.setdefault('JWT_SECRET', env.get('JWT_SECRET') or 'e2e')

import uvicorn  # noqa: E402
from yoyo import get_backend, read_migrations  # type: ignore[import-untyped]  # noqa: E402

from server import app  # noqa: E402
from security import hash_password  # noqa: E402

PASSWORD = 'e2e12345'  # nosec B105 - test-only password

SEED_SQL = """
INSERT INTO users (role_id, email, password_hash, display_name)
SELECT r.id, u.email, %(hash)s, u.display_name
FROM (
    VALUES
    ('admin', 'e2e.admin@example.com', 'e2e_admin'),
    ('owner', 'e2e.owner@example.com', 'e2e_owner')
) AS u (role, email, display_name)
INNER JOIN roles AS r ON u.role = r.name;

INSERT INTO venue_owners (user_id, venue_id)
SELECT u.id, v.id
FROM users AS u, venues AS v
WHERE u.email = 'e2e.owner@example.com' AND v.name = 'Opolski Rożen';

INSERT INTO venues (city_id, name, address, latitude, longitude)
SELECT c.id, 'Całodobowy Kebab', 'ul. Testowa 1', 50.6700, 17.9300
FROM cities AS c
WHERE c.name = 'Opole';

INSERT INTO opening_hours (venue_id, day_of_week, open_time, close_time)
SELECT v.id, d, '06:00', '05:59'
FROM venues AS v
CROSS JOIN generate_series(0, 6) AS d
WHERE v.name = 'Całodobowy Kebab';
"""


def reset_database() -> None:
    with psycopg.connect(SERVER_URL, autocommit=True) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{E2E_DB}" WITH (FORCE)')
        conn.execute(f'CREATE DATABASE "{E2E_DB}"')

    backend = get_backend(E2E_URL)
    with backend.lock():
        migrations = read_migrations(str(ROOT / 'migrations'))
        backend.apply_migrations(backend.to_apply(migrations))

    with psycopg.connect(E2E_URL, cursor_factory=psycopg.ClientCursor) as conn:
        conn.execute(SEED_SQL, {'hash': hash_password(PASSWORD)})


if __name__ == '__main__':
    reset_database()
    uvicorn.run(app, port=PORT)
