from __future__ import annotations

import os
import sys
import time
import asyncio
from pathlib import Path
from statistics import median
from contextlib import contextmanager
from urllib.parse import urlsplit, urlunsplit

import psycopg
from dotenv import dotenv_values

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

url = urlsplit(
    dotenv_values(ROOT / '.env').get('DATABASE_URL') or os.environ['DATABASE_URL']
)
BENCH_DB = url.path.lstrip('/') + '_bench'
BENCH_URL = urlunsplit(url._replace(path='/' + BENCH_DB))
SERVER_URL = urlunsplit(url._replace(path='/postgres'))

os.environ['DATABASE_URL'] = BENCH_URL
os.environ.setdefault('JWT_SECRET', 'bench')

import httpx  # noqa: E402
import asyncpg  # noqa: E402
from yoyo import get_backend, read_migrations  # type: ignore[import-untyped]  # noqa: E402

from server import app  # noqa: E402
from utils import get_conn  # noqa: E402

RUNS = 20
SKIPPED_MIGRATIONS = {'024_opole', '025_demo_reviews', '027_demo_accounts'}
COUNTS_SQL = """
SELECT
    (SELECT count(*) FROM users) AS users,
    (SELECT count(*) FROM venues) AS venues,
    (SELECT count(*) FROM opening_hours) AS opening_hours,
    (SELECT count(*) FROM menu_items) AS menu_items,
    (SELECT count(*) FROM reviews) AS reviews,
    (SELECT count(*) FROM review_scores) AS review_scores
"""


@contextmanager
def bench_database():
    with psycopg.connect(SERVER_URL, autocommit=True) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{BENCH_DB}" WITH (FORCE)')
        conn.execute(f'CREATE DATABASE "{BENCH_DB}"')

    backend = get_backend(BENCH_URL)
    migrations = read_migrations(str(ROOT / 'migrations'))
    migrations = migrations.filter(lambda m: m.id not in SKIPPED_MIGRATIONS)
    with backend.lock():
        backend.apply_migrations(backend.to_apply(migrations))

    try:
        yield
    finally:
        with psycopg.connect(SERVER_URL, autocommit=True) as conn:
            conn.execute(f'DROP DATABASE "{BENCH_DB}" WITH (FORCE)')


async def timed_get(client: httpx.AsyncClient, path: str, params: dict) -> list[float]:
    times = []
    for _ in range(RUNS):
        start = time.perf_counter()
        response = await client.get(path, params=params)
        times.append(time.perf_counter() - start)
        response.raise_for_status()
    return times


async def benchmark() -> bool:
    pool = await asyncpg.create_pool(BENCH_URL)

    async with pool.acquire() as conn:
        await conn.execute((ROOT / 'scripts' / 'bench_data.sql').read_text('utf-8'))
        for table, count in (await conn.fetchrow(COUNTS_SQL)).items():
            print(f'{table:<15}{count}')
        wroclaw = await conn.fetchval("SELECT id FROM cities WHERE name = 'Wrocław'")
        venue = await conn.fetchval(
            'SELECT min(id) FROM venues WHERE city_id = $1', wroclaw
        )

    async def get_pool_conn():
        async with pool.acquire() as conn:
            yield conn

    app.dependency_overrides[get_conn] = get_pool_conn

    near_rynek = {'lat': 51.11, 'lng': 17.03}
    ranking = {'city_id': wroclaw, 'page_size': 100}
    checks = [
        ('ranking Wrocławia', '/rankings', ranking, 2),
        ('ranking: sos', '/rankings/categories/sauce', ranking, 2),
        ('otwarte, 5 km', '/venues/open-now', {**near_rynek, 'radius_km': 5}, 1),
        ('otwarte, 50 km', '/venues/open-now', {**near_rynek, 'radius_km': 50}, 1),
        ('szczegóły lokalu', f'/venues/{venue}', {}, 1),
        ('opinie lokalu', f'/venues/{venue}/reviews', {}, 1),
    ]

    all_ok = True
    print(f'\n{"":<20}{"mediana":>9}{"max":>9}{"limit":>7}')

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url='http://bench'
    ) as client:
        for name, path, params, limit in checks:
            times = await timed_get(client, path, params)
            ok = max(times) < limit
            all_ok = all_ok and ok
            print(
                f'{name:<20}{median(times) * 1000:>7.0f}ms{max(times) * 1000:>7.0f}ms'
                f'{limit:>6}s  {"ok" if ok else "ZA WOLNO"}'
            )

    await pool.close()
    return all_ok


if __name__ == '__main__':
    with bench_database():
        passed = asyncio.run(benchmark())
    sys.exit(0 if passed else 1)
