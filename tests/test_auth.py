import pytest

from tests.conftest import PASSWORD
from tests.helpers import assert_error


REGISTER = {
    'email': 'New.User@Example.com',
    'password': 'long-enough',
    'display_name': 'new_user',
}


async def test_register_creates_user_with_profile(client, db):
    r = await client.post('/auth/register', json=REGISTER)

    assert r.status_code == 201, r.text
    body = r.json()
    assert body['email'] == 'new.user@example.com'
    assert body['display_name'] == 'new_user'
    assert body['role'] == 'user'
    assert body['is_active'] is True
    assert 'password_hash' not in body
    assert await db.fetchval(
        'SELECT EXISTS (SELECT 1 FROM user_profiles WHERE user_id = $1);', body['id']
    )


async def test_register_duplicate_email(client, user):
    r = await client.post(
        '/auth/register', json={**REGISTER, 'email': user['email'].upper()}
    )

    error = assert_error(r, 409, 'EMAIL_TAKEN')
    assert error['details'] == [{'field': 'email', 'message': 'Already registered.'}]


async def test_register_duplicate_display_name(client, user):
    r = await client.post(
        '/auth/register', json={**REGISTER, 'display_name': user['display_name']}
    )

    error = assert_error(r, 409, 'DISPLAY_NAME_TAKEN')
    assert error['details'][0]['field'] == 'display_name'


@pytest.mark.parametrize(
    'override, field',
    [
        ({'email': 'not-an-email'}, 'email'),
        ({'password': 'short'}, 'password'),
        ({'display_name': 'ab'}, 'display_name'),
        ({'display_name': 'has space'}, 'display_name'),
    ],
)
async def test_register_validation(client, override, field):
    r = await client.post('/auth/register', json={**REGISTER, **override})

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['message'] == 'Request body is invalid.'
    assert [d['field'] for d in error['details']] == [field]


async def test_register_then_login(client):
    await client.post('/auth/register', json=REGISTER)

    r = await client.post(
        '/auth/login',
        json={'email': 'new.user@example.com', 'password': REGISTER['password']},
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['token_type'] == 'bearer'
    assert body['expires_in'] == 3600
    assert body['user']['display_name'] == 'new_user'
    assert body['user']['role'] == 'user'

    me = await client.get(
        '/users/me', headers={'Authorization': f'Bearer {body["access_token"]}'}
    )
    assert me.status_code == 200
    assert me.json()['id'] == body['user']['id']


async def test_login_returns_role(client, admin):
    r = await client.post(
        '/auth/login', json={'email': admin['email'], 'password': PASSWORD}
    )

    assert r.status_code == 200
    assert r.json()['user']['role'] == 'admin'


async def test_login_wrong_password(client, user):
    r = await client.post(
        '/auth/login', json={'email': user['email'], 'password': 'wrong-password'}
    )

    assert_error(r, 401, 'INVALID_CREDENTIALS')


async def test_login_unknown_email(client):
    r = await client.post(
        '/auth/login', json={'email': 'nobody@example.com', 'password': PASSWORD}
    )

    assert_error(r, 401, 'INVALID_CREDENTIALS')


async def test_login_inactive_account(client, make_user):
    inactive = await make_user(is_active=False)

    r = await client.post(
        '/auth/login', json={'email': inactive['email'], 'password': PASSWORD}
    )

    assert_error(r, 403, 'ACCOUNT_INACTIVE')


async def test_login_is_case_insensitive(client):
    await client.post('/auth/register', json=REGISTER)

    r = await client.post(
        '/auth/login',
        json={'email': REGISTER['email'], 'password': REGISTER['password']},
    )

    assert r.status_code == 200
