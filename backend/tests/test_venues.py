from datetime import datetime, timezone

import pytest

from tests.helpers import assert_error

# Rynek, Wrocław. Within 1 km: Złoty Rożen (0 m), Nocny Kebab 24h, Sos i Mięso.
RYNEK = {'lat': 51.1102, 'lng': 17.0315, 'radius_km': 1}
WEDNESDAY_1PM = '2026-11-04T13:00:00+01:00'


async def test_list_venues_in_city(client, city_id):
    r = await client.get('/venues', params={'city_id': await city_id('Wrocław')})

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['total'] == 5
    assert len(body['items']) == 5
    assert {v['city']['name'] for v in body['items']} == {'Wrocław'}
    assert all(v['has_enough_reviews'] is False for v in body['items'])


async def test_list_venues_search(client, city_id):
    r = await client.get(
        '/venues', params={'city_id': await city_id('Wrocław'), 'q': 'kebab'}
    )

    body = r.json()
    assert body['total'] == 1
    assert [v['name'] for v in body['items']] == ['Nocny Kebab 24h']


async def test_list_venues_hides_inactive(client, db, city_id):
    await db.execute("UPDATE venues SET is_active = false WHERE name = 'Rollo Bros';")

    r = await client.get('/venues', params={'city_id': await city_id('Wrocław')})

    assert r.json()['total'] == 4


async def test_list_venues_requires_city(client):
    r = await client.get('/venues')

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == 'city_id'


async def test_list_venues_pagination(client, city_id):
    params = {'city_id': await city_id('Wrocław'), 'page_size': 2}

    first = await client.get('/venues', params=params)
    third = await client.get('/venues', params={**params, 'page': 3})

    assert first.json()['total'] == 5
    assert [v['name'] for v in first.json()['items']] == [
        'Anatolia Grill',
        'Nocny Kebab 24h',
    ]
    assert third.status_code == 200, third.text
    assert [v['name'] for v in third.json()['items']] == ['Złoty Rożen']


async def test_open_now(client):
    r = await client.get('/venues/open-now', params={**RYNEK, 'at': WEDNESDAY_1PM})

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['origin'] == {'lat': 51.1102, 'lng': 17.0315}
    assert body['radius_km'] == 1
    assert body['total'] == 3
    names = [v['name'] for v in body['items']]
    assert names == ['Złoty Rożen', 'Nocny Kebab 24h', 'Sos i Mięso']
    distances = [v['distance_m'] for v in body['items']]
    assert distances == sorted(distances)
    assert distances[0] == 0


async def test_open_now_after_midnight(client):
    r = await client.get(
        '/venues/open-now', params={**RYNEK, 'at': '2026-11-04T05:00:00+01:00'}
    )

    items = r.json()['items']
    assert [v['name'] for v in items] == ['Nocny Kebab 24h']
    assert items[0]['open_until'] == '06:00'
    assert items[0]['closes_after_midnight'] is True


async def test_open_now_uses_previous_day_hours(client):
    """Monday 03:00 is still inside Sunday's 11:00-04:00 shift."""
    r = await client.get(
        '/venues/open-now', params={**RYNEK, 'at': '2026-11-09T03:00:00+01:00'}
    )

    names = {v['name'] for v in r.json()['items']}
    assert names == {'Złoty Rożen', 'Nocny Kebab 24h'}


async def test_open_now_respects_closed_days(client):
    """Sos i Mięso has no Sunday hours."""
    r = await client.get(
        '/venues/open-now', params={**RYNEK, 'at': '2026-11-08T13:00:00+01:00'}
    )

    names = {v['name'] for v in r.json()['items']}
    assert names == {'Złoty Rożen', 'Nocny Kebab 24h'}


async def test_open_now_naive_time_is_warsaw(client):
    r = await client.get(
        '/venues/open-now', params={**RYNEK, 'at': '2026-11-04T05:00:00'}
    )

    at = datetime.fromisoformat(r.json()['at'])
    assert at == datetime(2026, 11, 4, 4, 0, tzinfo=timezone.utc)
    assert r.json()['total'] == 1


async def test_open_now_defaults_to_current_time(client):
    r = await client.get('/venues/open-now', params=RYNEK)

    assert r.status_code == 200
    assert r.json()['total'] <= 3


async def test_open_now_pagination(client):
    params = {**RYNEK, 'at': WEDNESDAY_1PM, 'page_size': 2}

    second = (await client.get('/venues/open-now', params={**params, 'page': 2})).json()

    assert second['total'] == 3
    assert [v['name'] for v in second['items']] == ['Sos i Mięso']


async def test_open_now_sort_by_rating(client, make_user, make_review, venue_id):
    far_but_good = await venue_id('Sos i Mięso')
    for _ in range(5):
        await make_review(await make_user(), far_but_good)

    r = await client.get(
        '/venues/open-now', params={**RYNEK, 'at': WEDNESDAY_1PM, 'sort': 'rating'}
    )

    assert [v['name'] for v in r.json()['items']] == [
        'Sos i Mięso',
        'Złoty Rożen',
        'Nocny Kebab 24h',
    ]


async def test_open_now_sort_by_name(client):
    r = await client.get(
        '/venues/open-now', params={**RYNEK, 'at': WEDNESDAY_1PM, 'sort': 'name'}
    )

    assert [v['name'] for v in r.json()['items']] == [
        'Nocny Kebab 24h',
        'Sos i Mięso',
        'Złoty Rożen',
    ]


@pytest.mark.parametrize(
    'override',
    [{'lat': 91}, {'lng': -181}, {'radius_km': 0}, {'radius_km': 51}, {'sort': 'x'}],
)
async def test_open_now_validation(client, override):
    r = await client.get('/venues/open-now', params={**RYNEK, **override})

    assert_error(r, 422, 'VALIDATION_ERROR')


async def test_venue_details(client, venue_id):
    vid = await venue_id('Złoty Rożen')

    r = await client.get(f'/venues/{vid}')

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['name'] == 'Złoty Rożen'
    assert body['address'] == 'Rynek 12'
    assert body['city']['name'] == 'Wrocław'
    assert body['kebab_index'] is None
    assert body['review_count'] == 0
    assert body['has_enough_reviews'] is False
    assert body['category_averages'] == dict.fromkeys(
        ['sauce', 'meat', 'portion', 'cleanliness', 'survival']
    )
    assert isinstance(body['is_open_now'], bool)
    assert len(body['opening_hours']) == 7
    assert body['opening_hours'][0] == {
        'day_of_week': 0,
        'open_time': '11:00',
        'close_time': '04:00',
    }
    menu = {m['name']: m['price'] for m in body['menu']}
    assert menu == {
        'Kebab w bułce': '24.00',
        'Kebab box duży': '32.00',
        'Rollo': '27.00',
    }
    assert [m['id'] for m in body['menu']] == sorted(m['id'] for m in body['menu'])
    assert body['can_edit'] is False


async def test_venue_details_with_reviews(client, make_user, make_review, venue_id):
    vid = await venue_id('Złoty Rożen')
    for score in (5, 5, 4, 4, 2):
        await make_review(await make_user(), vid, (score, 3, 3, 3, 3))

    body = (await client.get(f'/venues/{vid}')).json()

    assert body['review_count'] == 5
    assert body['has_enough_reviews'] is True
    assert body['category_averages']['sauce'] == 4.0
    assert body['category_averages']['meat'] == 3.0
    assert body['kebab_index'] == 55


async def test_venue_details_can_edit(client, owner, admin, user):
    url = f'/venues/{owner["venue_id"]}'

    for account, can_edit in ((owner, True), (admin, True), (user, False)):
        r = await client.get(url, headers=account['headers'])
        assert r.json()['can_edit'] is can_edit, account['role']


async def test_venue_details_owner_of_other_venue(client, owner, venue_id):
    vid = await venue_id('Rollo Bros')

    r = await client.get(f'/venues/{vid}', headers=owner['headers'])

    assert r.json()['can_edit'] is False


async def test_venue_details_not_found(client, db, venue_id):
    vid = await venue_id('Rollo Bros')
    await db.execute('UPDATE venues SET is_active = false WHERE id = $1;', vid)

    assert_error(await client.get(f'/venues/{vid}'), 404, 'NOT_FOUND')
    assert_error(await client.get('/venues/99999'), 404, 'NOT_FOUND')


async def test_venue_details_invalid_id(client):
    r = await client.get('/venues/0')

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['message'] == 'Path parameters is invalid.'


# --- reviews -----------------------------------------------------------------


async def test_list_reviews(client, make_user, make_review, venue_id):
    vid = await venue_id('Złoty Rożen')
    author = await make_user()
    await make_review(author, vid, (5, 4, 3, 2, 1), comment='Solid')

    r = await client.get(f'/venues/{vid}/reviews')

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['total'] == 1
    review = body['items'][0]
    assert review['author'] == {
        'id': author['id'],
        'display_name': author['display_name'],
    }
    assert review['comment'] == 'Solid'
    assert review['scores'] == {
        'sauce': 5,
        'meat': 4,
        'portion': 3,
        'cleanliness': 2,
        'survival': 1,
    }
    assert review['average'] == 3.0


async def test_list_reviews_sorting_and_pagination(
    client, make_user, make_review, venue_id
):
    vid = await venue_id('Złoty Rożen')
    ids = {}
    for score in (3, 5, 1):
        ids[score] = await make_review(await make_user(), vid, (score,) * 5)

    async def fetch(**params):
        r = await client.get(f'/venues/{vid}/reviews', params=params)
        return [item['id'] for item in r.json()['items']]

    assert await fetch(sort='newest') == [ids[1], ids[5], ids[3]]
    assert await fetch(sort='highest') == [ids[5], ids[3], ids[1]]
    assert await fetch(sort='lowest') == [ids[1], ids[3], ids[5]]
    assert await fetch(sort='highest', page=2, page_size=2) == [ids[1]]


async def test_list_reviews_hides_hidden_and_deleted(
    client, db, make_user, make_review, venue_id
):
    vid = await venue_id('Złoty Rożen')
    hidden = await make_review(await make_user(), vid)
    deleted = await make_review(await make_user(), vid)
    visible = await make_review(await make_user(), vid)
    await db.execute("UPDATE reviews SET status = 'hidden' WHERE id = $1;", hidden)
    await db.execute('UPDATE reviews SET is_active = false WHERE id = $1;', deleted)

    body = (await client.get(f'/venues/{vid}/reviews')).json()

    assert body['total'] == 1
    assert [i['id'] for i in body['items']] == [visible]


async def test_list_reviews_venue_not_found(client):
    assert_error(await client.get('/venues/99999/reviews'), 404, 'NOT_FOUND')


async def test_create_review(client, user, venue_id, scores):
    vid = await venue_id('Złoty Rożen')

    r = await client.post(
        f'/venues/{vid}/reviews',
        headers=user['headers'],
        json={'comment': '  Great sauce  ', 'scores': scores(5, 4, 4, 3, 4)},
    )

    assert r.status_code == 200, r.text
    body = r.json()
    review = body['review']
    assert review['venue_id'] == vid
    assert review['author']['id'] == user['id']
    assert review['comment'] == 'Great sauce'
    assert review['scores'] == scores(5, 4, 4, 3, 4)
    assert review['average'] == 4.0
    assert review['status'] == 'visible'
    assert body['venue_score'] == {
        'kebab_index': 0,
        'review_count': 1,
        'has_enough_reviews': False,
        'reviews_missing': 4,
    }
    assert [b['name'] for b in body['new_badges']] == ['Debiutant']


async def test_create_review_awards_badges_once(
    client, user, venue_id, make_review, scores
):
    await make_review(user, await venue_id('Rollo Bros'))
    await make_review(user, await venue_id('Sos i Mięso'))

    r = await client.post(
        f'/venues/{await venue_id("Złoty Rożen")}/reviews',
        headers=user['headers'],
        json={'scores': scores()},
    )

    body = r.json()
    assert body['review']['comment'] is None
    assert [b['name'] for b in body['new_badges']] == ['Smakosz']


async def test_create_review_reaches_kebab_index(
    client, make_user, make_review, venue_id, scores
):
    vid = await venue_id('Złoty Rożen')
    for _ in range(4):
        await make_review(await make_user(), vid, (3,) * 5)
    author = await make_user()

    r = await client.post(
        f'/venues/{vid}/reviews',
        headers=author['headers'],
        json={'scores': scores(3, 3, 3, 3, 3)},
    )

    assert r.json()['venue_score'] == {
        'kebab_index': 50,
        'review_count': 5,
        'has_enough_reviews': True,
        'reviews_missing': 0,
    }


async def test_create_review_twice(client, user, venue_id, scores):
    vid = await venue_id('Złoty Rożen')
    payload = {'scores': scores()}
    await client.post(f'/venues/{vid}/reviews', headers=user['headers'], json=payload)

    r = await client.post(
        f'/venues/{vid}/reviews', headers=user['headers'], json=payload
    )

    error = assert_error(r, 409, 'REVIEW_EXISTS')
    assert error['details'][0]['field'] == 'venue_id'


async def test_owner_cannot_review_own_venue(client, owner, scores):
    r = await client.post(
        f'/venues/{owner["venue_id"]}/reviews',
        headers=owner['headers'],
        json={'scores': scores()},
    )

    assert_error(r, 403, 'FORBIDDEN')


async def test_create_review_venue_not_found(client, user, scores):
    r = await client.post(
        '/venues/99999/reviews', headers=user['headers'], json={'scores': scores()}
    )

    assert_error(r, 404, 'NOT_FOUND')


async def test_create_review_requires_auth(client, venue_id, scores):
    vid = await venue_id('Złoty Rożen')

    r = await client.post(f'/venues/{vid}/reviews', json={'scores': scores()})

    assert_error(r, 401, 'UNAUTHORIZED')


@pytest.mark.parametrize(
    'payload, field',
    [
        (
            {
                'scores': {
                    'sauce': 6,
                    'meat': 5,
                    'portion': 5,
                    'cleanliness': 5,
                    'survival': 5,
                }
            },
            'scores.sauce',
        ),
        (
            {'scores': {'sauce': 5, 'meat': 5, 'portion': 5, 'cleanliness': 5}},
            'scores.survival',
        ),
        (
            {
                'scores': {
                    'sauce': 5,
                    'meat': 5,
                    'portion': 5,
                    'cleanliness': 5,
                    'survival': 5,
                    'vibe': 5,
                }
            },
            'scores.vibe',
        ),
        (
            {
                'comment': 'x' * 1001,
                'scores': {
                    'sauce': 5,
                    'meat': 5,
                    'portion': 5,
                    'cleanliness': 5,
                    'survival': 5,
                },
            },
            'comment',
        ),
        ({}, 'scores'),
    ],
)
async def test_create_review_validation(client, user, venue_id, payload, field):
    vid = await venue_id('Złoty Rożen')

    r = await client.post(
        f'/venues/{vid}/reviews', headers=user['headers'], json=payload
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == field


# --- opening hours -----------------------------------------------------------


def _day(day, open_time='10:00', close_time='22:00'):
    return {'day_of_week': day, 'open_time': open_time, 'close_time': close_time}


async def test_set_opening_hours(client, owner):
    r = await client.put(
        f'/venues/{owner["venue_id"]}/opening-hours',
        headers=owner['headers'],
        json={'days': [_day(2, '12:00', '02:00'), _day(1)]},
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['venue_id'] == owner['venue_id']
    assert body['opening_hours'] == [_day(1), _day(2, '12:00', '02:00')]
    assert body['updated_at']

    details = (await client.get(f'/venues/{owner["venue_id"]}')).json()
    assert details['opening_hours'] == body['opening_hours']


async def test_set_opening_hours_can_reopen_day(client, owner):
    url = f'/venues/{owner["venue_id"]}/opening-hours'
    await client.put(url, headers=owner['headers'], json={'days': [_day(1)]})

    r = await client.put(
        url, headers=owner['headers'], json={'days': [_day(1), _day(3)]}
    )

    assert [d['day_of_week'] for d in r.json()['opening_hours']] == [1, 3]


async def test_set_opening_hours_empty_closes_venue(client, owner):
    r = await client.put(
        f'/venues/{owner["venue_id"]}/opening-hours',
        headers=owner['headers'],
        json={'days': []},
    )

    assert r.status_code == 200
    assert r.json()['opening_hours'] == []


async def test_admin_can_set_opening_hours(client, admin, venue_id):
    vid = await venue_id('Rollo Bros')

    r = await client.put(
        f'/venues/{vid}/opening-hours',
        headers=admin['headers'],
        json={'days': [_day(0)]},
    )

    assert r.status_code == 200


async def test_set_opening_hours_forbidden(client, user, venue_id):
    vid = await venue_id('Złoty Rożen')

    r = await client.put(
        f'/venues/{vid}/opening-hours',
        headers=user['headers'],
        json={'days': [_day(0)]},
    )

    assert_error(r, 403, 'FORBIDDEN')


async def test_set_opening_hours_venue_not_found(client, admin):
    r = await client.put(
        '/venues/99999/opening-hours', headers=admin['headers'], json={'days': []}
    )

    assert_error(r, 404, 'NOT_FOUND')


@pytest.mark.parametrize(
    'days, message',
    [
        (
            [_day(1), _day(1)],
            'Day 1 (poniedziałek) appears twice: days[0] and days[1].',
        ),
        (
            [_day(5, '12:00', '04:00'), _day(6, '03:00', '22:00')],
            'Piątek closes at 04:00, but sobota opens earlier, at 03:00.',
        ),
        (
            [_day(6, '12:00', '04:00'), _day(0, '03:00', '22:00')],
            'Sobota closes at 04:00, but niedziela opens earlier, at 03:00.',
        ),
        ([_day(1, '10:00', '10:00')], 'open_time and close_time must differ'),
        ([_day(1, '10:00:30', '22:00')], 'Use HH:MM without seconds or timezone'),
        ([_day(7)], 'Input should be less than or equal to 6'),
        (
            [_day(d) for d in range(7)] + [_day(0)],
            'List should have at most 7 items after validation, not 8',
        ),
    ],
)
async def test_set_opening_hours_validation(client, owner, days, message):
    r = await client.put(
        f'/venues/{owner["venue_id"]}/opening-hours',
        headers=owner['headers'],
        json={'days': days},
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert message in [d['message'] for d in error['details']]


# --- menu items --------------------------------------------------------------


async def test_add_menu_item(client, owner):
    r = await client.post(
        f'/venues/{owner["venue_id"]}/menu-items',
        headers=owner['headers'],
        json={'name': '  Kebab talerz XXL  ', 'price': '38.5'},
    )

    assert r.status_code == 201, r.text
    body = r.json()
    assert body['venue_id'] == owner['venue_id']
    assert body['name'] == 'Kebab talerz XXL'
    assert body['price'] == '38.50'

    menu = (await client.get(f'/venues/{owner["venue_id"]}')).json()['menu']
    assert menu[-1] == {'id': body['id'], 'name': body['name'], 'price': '38.50'}


async def test_add_menu_item_forbidden(client, user, venue_id):
    vid = await venue_id('Złoty Rożen')

    r = await client.post(
        f'/venues/{vid}/menu-items',
        headers=user['headers'],
        json={'name': 'X1', 'price': 1},
    )

    assert_error(r, 403, 'FORBIDDEN')


async def test_add_menu_item_venue_not_found(client, admin):
    r = await client.post(
        '/venues/99999/menu-items',
        headers=admin['headers'],
        json={'name': 'X1', 'price': 1},
    )

    assert_error(r, 404, 'NOT_FOUND')


@pytest.mark.parametrize(
    'payload, field',
    [
        ({'name': 'X', 'price': 10}, 'name'),
        ({'name': ' X ', 'price': 10}, 'name'),
        ({'name': 'Kebab', 'price': 0}, 'price'),
        ({'name': 'Kebab', 'price': '10.123'}, 'price'),
        ({'name': 'Kebab', 'price': '12345.00'}, 'price'),
        ({'name': 'Kebab'}, 'price'),
    ],
)
async def test_add_menu_item_validation(client, owner, payload, field):
    r = await client.post(
        f'/venues/{owner["venue_id"]}/menu-items',
        headers=owner['headers'],
        json=payload,
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == field


@pytest.fixture
async def menu_item(db, owner):
    return await db.fetchval(
        "SELECT id FROM menu_items WHERE venue_id = $1 AND name = 'Rollo';",
        owner['venue_id'],
    )


async def test_update_menu_item_price(client, owner, menu_item):
    r = await client.patch(
        f'/venues/{owner["venue_id"]}/menu-items/{menu_item}',
        headers=owner['headers'],
        json={'price': '29.99'},
    )

    assert r.status_code == 200, r.text
    assert r.json()['name'] == 'Rollo'
    assert r.json()['price'] == '29.99'


async def test_update_menu_item_name(client, owner, menu_item):
    r = await client.patch(
        f'/venues/{owner["venue_id"]}/menu-items/{menu_item}',
        headers=owner['headers'],
        json={'name': ' Rollo XL '},
    )

    assert r.json()['name'] == 'Rollo XL'
    assert r.json()['price'] == '27.00'


async def test_update_menu_item_not_in_venue(client, admin, menu_item, venue_id):
    other = await venue_id('Rollo Bros')

    r = await client.patch(
        f'/venues/{other}/menu-items/{menu_item}',
        headers=admin['headers'],
        json={'price': 1},
    )

    error = assert_error(r, 404, 'NOT_FOUND')
    assert error['message'] == f'Menu item {menu_item} not found in venue {other}.'


async def test_update_menu_item_forbidden(client, user, owner, menu_item):
    r = await client.patch(
        f'/venues/{owner["venue_id"]}/menu-items/{menu_item}',
        headers=user['headers'],
        json={'price': 1},
    )

    assert_error(r, 403, 'FORBIDDEN')


async def test_update_menu_item_venue_not_found(client, admin, menu_item):
    r = await client.patch(
        f'/venues/99999/menu-items/{menu_item}',
        headers=admin['headers'],
        json={'price': 1},
    )

    assert_error(r, 404, 'NOT_FOUND')


@pytest.mark.parametrize(
    'payload, message',
    [
        ({}, 'Provide at least one field to update.'),
        ({'name': None}, 'Field cannot be null.'),
        ({'price': None}, 'Field cannot be null.'),
        ({'colour': 'red'}, 'Extra inputs are not permitted'),
    ],
)
async def test_update_menu_item_validation(client, owner, menu_item, payload, message):
    r = await client.patch(
        f'/venues/{owner["venue_id"]}/menu-items/{menu_item}',
        headers=owner['headers'],
        json=payload,
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['message'] == message


async def test_delete_menu_item(client, owner, menu_item):
    url = f'/venues/{owner["venue_id"]}/menu-items/{menu_item}'

    r = await client.delete(url, headers=owner['headers'])

    assert r.status_code == 204
    assert r.content == b''
    menu = (await client.get(f'/venues/{owner["venue_id"]}')).json()['menu']
    assert menu_item not in [m['id'] for m in menu]
    assert_error(await client.delete(url, headers=owner['headers']), 404, 'NOT_FOUND')


async def test_delete_menu_item_forbidden(client, user, owner, menu_item):
    r = await client.delete(
        f'/venues/{owner["venue_id"]}/menu-items/{menu_item}', headers=user['headers']
    )

    assert_error(r, 403, 'FORBIDDEN')


async def test_delete_menu_item_venue_not_found(client, admin, menu_item):
    r = await client.delete(
        f'/venues/99999/menu-items/{menu_item}', headers=admin['headers']
    )

    assert_error(r, 404, 'NOT_FOUND')


# --- user creates own venue (POST /venues) -----------------------------------

OWN_VENUE = {
    'name': 'Kebab u Ani',
    'address': 'Testowa 1',
    'latitude': 51.1,
    'longitude': 17.03,
}


async def test_create_own_venue_makes_user_owner(client, user, city_id):
    wroclaw = await city_id('Wrocław')

    r = await client.post(
        '/venues', headers=user['headers'], json={**OWN_VENUE, 'city_id': wroclaw}
    )

    assert r.status_code == 201, r.text
    body = r.json()
    assert body['city'] == {'id': wroclaw, 'name': 'Wrocław'}
    assert body['name'] == 'Kebab u Ani'
    assert body['kebab_index'] == 0
    assert body['has_enough_reviews'] is False

    me = await client.get('/users/me', headers=user['headers'])
    assert me.json()['role'] == 'owner'
    venues = await client.get('/users/me/venues', headers=user['headers'])
    assert [v['id'] for v in venues.json()['items']] == [body['id']]
    details = await client.get(f'/venues/{body["id"]}', headers=user['headers'])
    assert details.json()['can_edit'] is True


async def test_create_own_venue_keeps_admin_role(client, admin, city_id):
    r = await client.post(
        '/venues',
        headers=admin['headers'],
        json={**OWN_VENUE, 'city_id': await city_id('Wrocław')},
    )

    assert r.status_code == 201, r.text
    me = await client.get('/users/me', headers=admin['headers'])
    assert me.json()['role'] == 'admin'


async def test_create_own_venue_requires_login(client):
    r = await client.post('/venues', json={**OWN_VENUE, 'city_id': 1})

    assert_error(r, 401, 'UNAUTHORIZED')


async def test_create_own_venue_inactive_account(client, make_user):
    inactive = await make_user(is_active=False)

    r = await client.post(
        '/venues', headers=inactive['headers'], json={**OWN_VENUE, 'city_id': 1}
    )

    assert_error(r, 403, 'ACCOUNT_INACTIVE')


async def test_create_own_venue_unknown_city_creates_nothing(client, user, db):
    before = await db.fetchval('SELECT count(*) FROM venues')

    r = await client.post(
        '/venues', headers=user['headers'], json={**OWN_VENUE, 'city_id': 9999}
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'] == [
        {'field': 'city_id', 'message': 'City 9999 does not exist.'}
    ]
    assert await db.fetchval('SELECT count(*) FROM venues') == before
    me = await client.get('/users/me', headers=user['headers'])
    assert me.json()['role'] == 'user'


@pytest.mark.parametrize(
    'override, field',
    [
        ({'latitude': 91}, 'latitude'),
        ({'longitude': -181}, 'longitude'),
        ({'name': 'X'}, 'name'),
        ({'address': '  ab  '}, 'address'),
        ({'city_id': 0}, 'city_id'),
        ({'extra': 1}, 'extra'),
    ],
)
async def test_create_own_venue_validation(client, user, override, field):
    r = await client.post(
        '/venues', headers=user['headers'], json={**OWN_VENUE, 'city_id': 1, **override}
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == field
