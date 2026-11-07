import httpx
import psycopg
import pytest
from fastapi import FastAPI
from psycopg import errors as pg

from errors import ApiError, _field, register_error_handlers
from tests.helpers import assert_error


@pytest.mark.parametrize(
    'loc, expected',
    [
        (('body', 'scores', 'sauce'), 'scores.sauce'),
        (('body', 'days', 2, 'close_time'), 'days[2].close_time'),
        (('body',), 'body'),
        (('query', 'q'), 'q'),
        (('custom', 'x'), 'custom.x'),
    ],
)
def test_field(loc, expected):
    assert _field(loc) == expected


async def test_unknown_route(client):
    r = await client.get('/nope')

    error = assert_error(r, 404, 'NOT_FOUND')
    assert error['details'] == []


async def test_method_not_allowed(client):
    r = await client.put('/cities')

    assert_error(r, 405, 'METHOD_NOT_ALLOWED')


async def test_missing_body(client):
    r = await client.post('/auth/login')

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['message'] == 'Request body is invalid.'
    assert error['details'][0]['field'] == 'body'


def _capture(database: str, sql: str) -> psycopg.Error:
    with psycopg.connect(database) as conn:
        with pytest.raises(psycopg.Error) as info:
            conn.execute(sql)
        conn.rollback()
    return info.value


@pytest.fixture(scope='module')
def db_errors(database):
    """Real psycopg errors, so the handlers see genuine diagnostics."""
    return {
        'unique_email': _capture(
            database,
            'INSERT INTO users (role_id, email, password_hash, display_name) VALUES '
            "(1, 'dup@example.com', 'x', 'dup_a'), (1, 'dup@example.com', 'x', 'dup_b');",
        ),
        'unique_other': _capture(database, "INSERT INTO roles (name) VALUES ('user');"),
        'check': _capture(
            database,
            'INSERT INTO venues (city_id, name, address, latitude, longitude) '
            "VALUES (1, 'X', 'Y', 100, 0);",
        ),
        'fk': _capture(
            database,
            'INSERT INTO venues (city_id, name, address, latitude, longitude) '
            "VALUES (9999, 'X', 'Y', 0, 0);",
        ),
        'raise': _capture(database, 'CALL sp_add_review(1, 1, NULL, ARRAY[1, 2]);'),
    }


@pytest.fixture
async def error_client(db_errors):
    mini = FastAPI()
    register_error_handlers(mini)

    @mini.get('/raise/{name}')
    async def raise_error(name: str):
        if name == 'api':
            raise ApiError(
                418, 'TEAPOT', 'Short and stout.', [{'field': 'f', 'message': 'm'}]
            )
        if name == 'crash':
            raise RuntimeError('boom')
        raise db_errors[name]

    transport = httpx.ASGITransport(app=mini, raise_app_exceptions=False)
    async with httpx.AsyncClient(transport=transport, base_url='http://test') as c:
        yield c


async def test_api_error_handler(error_client):
    error = assert_error(await error_client.get('/raise/api'), 418, 'TEAPOT')

    assert error == {
        'code': 'TEAPOT',
        'message': 'Short and stout.',
        'details': [{'field': 'f', 'message': 'm'}],
    }


async def test_unhandled_error_handler(error_client):
    error = assert_error(await error_client.get('/raise/crash'), 500, 'INTERNAL_ERROR')

    assert error['message'] == 'Something went wrong.'


async def test_unique_violation_known_constraint(error_client, db_errors):
    assert isinstance(db_errors['unique_email'], pg.UniqueViolation)

    error = assert_error(
        await error_client.get('/raise/unique_email'), 409, 'EMAIL_TAKEN'
    )

    assert error['details'] == [{'field': 'email', 'message': 'Already exists.'}]


async def test_unique_violation_unknown_constraint(error_client):
    error = assert_error(await error_client.get('/raise/unique_other'), 409, 'CONFLICT')

    assert error['details'] == []


async def test_check_violation(error_client, db_errors):
    assert isinstance(db_errors['check'], pg.CheckViolation)

    error = assert_error(
        await error_client.get('/raise/check'), 422, 'VALIDATION_ERROR'
    )

    assert error['message'] == 'Value violates a database constraint.'
    assert error['details'][0]['field'] == 'venues_latitude_check'


async def test_foreign_key_violation(error_client, db_errors):
    assert isinstance(db_errors['fk'], pg.ForeignKeyViolation)

    error = assert_error(await error_client.get('/raise/fk'), 422, 'VALIDATION_ERROR')

    assert error['message'] == 'Referenced resource does not exist.'


async def test_raise_exception(error_client, db_errors):
    assert isinstance(db_errors['raise'], pg.RaiseException)

    error = assert_error(
        await error_client.get('/raise/raise'), 422, 'VALIDATION_ERROR'
    )

    assert error['message'] == 'Wymagane jest 5 ocen'
