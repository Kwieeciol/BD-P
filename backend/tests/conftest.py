from __future__ import annotations
from typing import Any, AsyncGenerator, Awaitable, Callable

import os
import itertools
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import psycopg
import pytest
from dotenv import dotenv_values

ROOT = Path(__file__).parent.parent
_env = dotenv_values(ROOT / '.env')


def _test_database_url() -> str:
    if url := os.environ.get('TEST_DATABASE_URL'):
        return url
    base = urlsplit(_env.get('DATABASE_URL') or os.environ['DATABASE_URL'])
    return urlunsplit(base._replace(path=base.path + '_test'))


# Must be set before server/security are imported (load_dotenv never overrides).
TEST_DATABASE_URL = _test_database_url()
os.environ['DATABASE_URL'] = TEST_DATABASE_URL
os.environ.setdefault('JWT_SECRET', _env.get('JWT_SECRET') or 'test-secret')

import asyncpg  # noqa: E402
import httpx  # noqa: E402
from yoyo import get_backend, read_migrations  # type: ignore[import-untyped]  # noqa: E402

from server import app  # noqa: E402
from utils import get_conn  # noqa: E402
from security import create_access_token, hash_password  # noqa: E402

PASSWORD = 'secret-password'
PASSWORD_HASH = hash_password(PASSWORD)
SCORE_KEYS = ('sauce', 'meat', 'portion', 'cleanliness', 'survival')


@pytest.fixture(scope='session', autouse=True)
def database() -> str:
    """Recreate the test database from scratch and apply all migrations."""
    parts = urlsplit(TEST_DATABASE_URL)
    db_name = parts.path.lstrip('/')
    assert db_name.endswith('_test'), f'Refusing to use non-test database {db_name!r}'

    admin_url = urlunsplit(parts._replace(path='/postgres'))
    with psycopg.connect(admin_url, autocommit=True) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{db_name}" WITH (FORCE)')
        conn.execute(f'CREATE DATABASE "{db_name}"')

    backend = get_backend(TEST_DATABASE_URL)
    migrations = read_migrations(str(ROOT / 'migrations'))
    with backend.lock():
        backend.apply_migrations(backend.to_apply(migrations))
    return TEST_DATABASE_URL


@pytest.fixture
async def db(database: str) -> AsyncGenerator[asyncpg.Connection]:
    """A connection whose changes are rolled back after each test."""
    conn = await asyncpg.connect(database)
    tx = conn.transaction()
    await tx.start()
    try:
        yield conn
    finally:
        await tx.rollback()
        await conn.close()


@pytest.fixture
async def client(db: asyncpg.Connection) -> AsyncGenerator[httpx.AsyncClient]:
    async def override_get_conn():
        yield db

    app.dependency_overrides[get_conn] = override_get_conn
    transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url='http://test') as c:
        yield c
    app.dependency_overrides.clear()


_counter = itertools.count(1)

MakeUser = Callable[..., Awaitable[dict[str, Any]]]


@pytest.fixture
def make_user(db: asyncpg.Connection) -> MakeUser:
    async def factory(role: str = 'user', is_active: bool = True) -> dict[str, Any]:
        n = next(_counter)
        row = await db.fetchrow(
            'INSERT INTO users (role_id, email, password_hash, display_name, is_active) '
            'VALUES ((SELECT id FROM roles WHERE name = $1), $2, $3, $4, $5) '
            'RETURNING id, email, display_name;',
            role,
            f'user{n}@example.com',
            PASSWORD_HASH,
            f'user_{n}',
            is_active,
        )
        assert row is not None
        await db.execute('INSERT INTO user_profiles (user_id) VALUES ($1);', row['id'])
        token = create_access_token(row['id'], role)
        return {
            **dict(row),
            'role': role,
            'token': token,
            'headers': {'Authorization': f'Bearer {token}'},
        }

    return factory


@pytest.fixture
async def user(make_user: MakeUser) -> dict[str, Any]:
    return await make_user()


@pytest.fixture
async def admin(make_user: MakeUser) -> dict[str, Any]:
    return await make_user('admin')


@pytest.fixture
def venue_id(db: asyncpg.Connection) -> Callable[[str], Awaitable[int]]:
    async def lookup(name: str) -> int:
        return await db.fetchval('SELECT id FROM venues WHERE name = $1;', name)

    return lookup


@pytest.fixture
def city_id(db: asyncpg.Connection) -> Callable[[str], Awaitable[int]]:
    async def lookup(name: str) -> int:
        return await db.fetchval('SELECT id FROM cities WHERE name = $1;', name)

    return lookup


@pytest.fixture
async def owner(
    make_user: MakeUser, db: asyncpg.Connection, venue_id
) -> dict[str, Any]:
    """An owner of 'Złoty Rożen'."""
    owner = await make_user('owner')
    owner['venue_id'] = await venue_id('Złoty Rożen')
    owner['link_id'] = await db.fetchval(
        'INSERT INTO venue_owners (user_id, venue_id) VALUES ($1, $2) RETURNING id;',
        owner['id'],
        owner['venue_id'],
    )
    return owner


@pytest.fixture
def make_review(db: asyncpg.Connection) -> Callable[..., Awaitable[int]]:
    async def factory(
        author: dict[str, Any],
        venue: int,
        scores: tuple[int, int, int, int, int] = (5, 5, 5, 5, 5),
        comment: str | None = None,
    ) -> int:
        row = await db.fetchrow(
            'CALL sp_add_review($1::int, $2::int, $3::text, $4::int[]);',
            author['id'],
            venue,
            comment,
            list(scores),
        )
        assert row is not None
        return row['p_review_id']

    return factory


@pytest.fixture
def scores() -> Callable[..., dict[str, int]]:
    def build(*values: int) -> dict[str, int]:
        values = values or (5, 5, 5, 5, 5)
        return dict(zip(SCORE_KEYS, values))

    return build
