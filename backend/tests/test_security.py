from datetime import datetime, timedelta, timezone

import jwt

from security import ALGORITHM, SECRET_KEY, create_access_token, verify_password
from tests.conftest import PASSWORD, PASSWORD_HASH
from tests.helpers import assert_error


def test_verify_password():
    assert verify_password(PASSWORD, PASSWORD_HASH)
    assert not verify_password('wrong', PASSWORD_HASH)
    assert not verify_password(PASSWORD, None)


def test_access_token_payload():
    payload = jwt.decode(
        create_access_token(7, 'owner'), SECRET_KEY, algorithms=[ALGORITHM]
    )

    assert payload['sub'] == '7'
    assert payload['role'] == 'owner'
    assert payload['exp'] - payload['iat'] == 3600


async def test_missing_token(client):
    r = await client.get('/users/me')

    error = assert_error(r, 401, 'UNAUTHORIZED')
    assert error['message'] == 'Missing access token.'


async def test_invalid_token(client):
    r = await client.get('/users/me', headers={'Authorization': 'Bearer garbage'})

    error = assert_error(r, 401, 'UNAUTHORIZED')
    assert error['message'] == 'Invalid access token.'


async def test_token_signed_with_other_secret(client, user):
    token = jwt.encode({'sub': str(user['id'])}, 'other-secret', algorithm=ALGORITHM)

    r = await client.get('/users/me', headers={'Authorization': f'Bearer {token}'})

    assert_error(r, 401, 'UNAUTHORIZED')


async def test_expired_token(client, user):
    past = datetime.now(timezone.utc) - timedelta(hours=2)
    token = jwt.encode(
        {'sub': str(user['id']), 'iat': past, 'exp': past + timedelta(hours=1)},
        SECRET_KEY,
        algorithm=ALGORITHM,
    )

    r = await client.get('/users/me', headers={'Authorization': f'Bearer {token}'})

    error = assert_error(r, 401, 'UNAUTHORIZED')
    assert error['message'] == 'Access token has expired.'


async def test_token_for_deleted_user(client):
    token = create_access_token(999_999, 'user')

    r = await client.get('/users/me', headers={'Authorization': f'Bearer {token}'})

    error = assert_error(r, 401, 'UNAUTHORIZED')
    assert error['message'] == 'User no longer exists.'


async def test_token_for_inactive_user(client, make_user):
    inactive = await make_user(is_active=False)

    r = await client.get('/users/me', headers=inactive['headers'])

    assert_error(r, 403, 'ACCOUNT_INACTIVE')


async def test_role_is_read_from_database_not_token(client, user):
    """A forged 'admin' role claim must not grant admin access."""
    token = create_access_token(user['id'], 'admin')

    r = await client.get('/admin/users', headers={'Authorization': f'Bearer {token}'})

    assert_error(r, 403, 'FORBIDDEN')


async def test_optional_auth_rejects_bad_token(client, venue_id):
    vid = await venue_id('Złoty Rożen')

    r = await client.get(f'/venues/{vid}', headers={'Authorization': 'Bearer garbage'})

    assert_error(r, 401, 'UNAUTHORIZED')
