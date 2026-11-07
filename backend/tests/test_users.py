import pytest

from tests.helpers import assert_error


async def test_me(client, user):
    r = await client.get('/users/me', headers=user['headers'])

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['id'] == user['id']
    assert body['email'] == user['email']
    assert body['role'] == 'user'
    assert body['profile'] == {'home_city': None, 'avatar_url': None, 'bio': None}
    assert body['stats'] == {'review_count': 0}
    assert body['badges'] == []


async def test_me_shows_home_city(client, db, user, city_id):
    krakow = await city_id('Kraków')
    await db.execute(
        'UPDATE user_profiles SET home_city_id = $1 WHERE user_id = $2;',
        krakow,
        user['id'],
    )

    r = await client.get('/users/me', headers=user['headers'])

    assert r.json()['profile']['home_city'] == {'id': krakow, 'name': 'Kraków'}


async def test_me_with_badges(client, user, make_review, venue_id):
    await make_review(user, await venue_id('Złoty Rożen'))

    r = await client.get('/users/me', headers=user['headers'])

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['stats'] == {'review_count': 1}
    assert [b['name'] for b in body['badges']] == ['Debiutant']


async def test_update_profile(client, user, city_id):
    wroclaw = await city_id('Wrocław')

    r = await client.patch(
        '/users/me/profile',
        headers=user['headers'],
        json={
            'home_city_id': wroclaw,
            'avatar_url': 'https://example.com/a.png',
            'bio': '  Kebab lover  ',
        },
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['home_city'] == {'id': wroclaw, 'name': 'Wrocław'}
    assert body['avatar_url'] == 'https://example.com/a.png'
    assert body['bio'] == 'Kebab lover'
    assert body['updated_at']


async def test_update_profile_is_partial(client, user, city_id):
    wroclaw = await city_id('Wrocław')
    await client.patch(
        '/users/me/profile',
        headers=user['headers'],
        json={'home_city_id': wroclaw, 'bio': 'first'},
    )

    r = await client.patch(
        '/users/me/profile', headers=user['headers'], json={'bio': 'second'}
    )

    body = r.json()
    assert body['bio'] == 'second'
    assert body['home_city']['id'] == wroclaw


async def test_update_profile_clears_fields(client, user, city_id):
    await client.patch(
        '/users/me/profile',
        headers=user['headers'],
        json={'home_city_id': await city_id('Wrocław'), 'bio': 'x'},
    )

    r = await client.patch(
        '/users/me/profile',
        headers=user['headers'],
        json={'home_city_id': None, 'bio': '   '},
    )

    body = r.json()
    assert body['home_city'] is None
    assert body['bio'] is None


async def test_update_profile_recreates_missing_profile(client, db, user):
    await db.execute('DELETE FROM user_profiles WHERE user_id = $1;', user['id'])

    r = await client.patch(
        '/users/me/profile', headers=user['headers'], json={'bio': 'hello'}
    )

    assert r.status_code == 200
    assert r.json()['bio'] == 'hello'


async def test_update_profile_unknown_city(client, user):
    r = await client.patch(
        '/users/me/profile', headers=user['headers'], json={'home_city_id': 9999}
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == 'home_city_id'


async def test_update_profile_empty_body(client, user):
    r = await client.patch('/users/me/profile', headers=user['headers'], json={})

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['message'] == 'Provide at least one field to update.'


@pytest.mark.parametrize(
    'payload, field',
    [
        ({'avatar_url': 'ftp://example.com/a.png'}, 'avatar_url'),
        ({'bio': 'x' * 501}, 'bio'),
        ({'home_city_id': 0}, 'home_city_id'),
        ({'nickname': 'x'}, 'nickname'),
    ],
)
async def test_update_profile_validation(client, user, payload, field):
    r = await client.patch('/users/me/profile', headers=user['headers'], json=payload)

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == field


async def test_update_profile_requires_auth(client):
    r = await client.patch('/users/me/profile', json={'bio': 'x'})

    assert_error(r, 401, 'UNAUTHORIZED')


async def test_my_venues_for_owner(client, owner):
    r = await client.get('/users/me/venues', headers=owner['headers'])

    assert r.status_code == 200, r.text
    items = r.json()['items']
    assert len(items) == 1
    assert items[0]['id'] == owner['venue_id']
    assert items[0]['name'] == 'Złoty Rożen'
    assert items[0]['city']['name'] == 'Wrocław'
    assert items[0]['review_count'] == 0
    assert items[0]['kebab_index'] == 0


async def test_my_venues_empty_for_regular_user(client, user):
    r = await client.get('/users/me/venues', headers=user['headers'])

    assert r.status_code == 200
    assert r.json() == {'items': []}
