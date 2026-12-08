import pytest

from tests.helpers import assert_error

REASON = 'Spam'


@pytest.fixture
async def reported(db, make_user, make_review, venue_id):
    author = await make_user()
    review_id = await make_review(author, await venue_id('Złoty Rożen'), comment='Buy!')
    reporters = [await make_user(), await make_user()]
    report_ids = [
        await db.fetchval(
            'INSERT INTO reports (review_id, reporter_id, reason) '
            'VALUES ($1, $2, $3) RETURNING id;',
            review_id,
            reporter['id'],
            REASON,
        )
        for reporter in reporters
    ]
    return {
        'review_id': review_id,
        'author': author,
        'reporters': reporters,
        'report_ids': report_ids,
    }


@pytest.mark.parametrize(
    'method, url',
    [
        ('GET', '/admin/reports'),
        ('PATCH', '/admin/reports/1'),
        ('GET', '/admin/users'),
        ('PATCH', '/admin/users/1'),
        ('GET', '/admin/venues'),
        ('POST', '/admin/venues'),
        ('PATCH', '/admin/venues/1'),
        ('POST', '/admin/venue-owners'),
        ('DELETE', '/admin/venue-owners/1'),
    ],
)
async def test_admin_endpoints_require_admin(client, user, owner, method, url):
    assert_error(await client.request(method, url), 401, 'UNAUTHORIZED')
    for account in (user, owner):
        r = await client.request(method, url, headers=account['headers'], json={})
        assert_error(r, 403, 'FORBIDDEN')


async def test_list_pending_reports(client, admin, reported):
    r = await client.get('/admin/reports', headers=admin['headers'])

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['total'] == 2
    first = body['items'][0]
    assert first['id'] == reported['report_ids'][0]
    assert first['status'] == 'pending'
    assert first['reason'] == REASON
    assert first['reporter']['id'] == reported['reporters'][0]['id']
    assert first['review'] == {
        'id': reported['review_id'],
        'status': 'visible',
        'comment': 'Buy!',
        'author': {
            'id': reported['author']['id'],
            'display_name': reported['author']['display_name'],
        },
        'venue': {'id': first['review']['venue']['id'], 'name': 'Złoty Rożen'},
    }
    assert first['report_count_for_review'] == 2
    assert first['resolved_by'] is None
    assert first['resolved_at'] is None


async def test_list_reports_pagination(client, admin, reported):
    r = await client.get(
        '/admin/reports', headers=admin['headers'], params={'page': 2, 'page_size': 1}
    )

    body = r.json()
    assert body['total'] == 2
    assert [i['id'] for i in body['items']] == [reported['report_ids'][1]]


async def test_list_reports_filter_rejected_empty(client, admin, reported):
    r = await client.get(
        '/admin/reports', headers=admin['headers'], params={'status': 'rejected'}
    )

    assert r.json()['total'] == 0
    assert r.json()['items'] == []


async def test_list_resolved_reports(client, admin, reported):
    await client.patch(
        f'/admin/reports/{reported["report_ids"][0]}',
        headers=admin['headers'],
        json={'decision': 'rejected'},
    )

    r = await client.get(
        '/admin/reports', headers=admin['headers'], params={'status': 'all'}
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['total'] == 2
    resolved, pending = body['items']
    assert resolved['status'] == 'rejected'
    assert resolved['resolved_by'] == {
        'id': admin['id'],
        'display_name': admin['display_name'],
    }
    assert resolved['resolved_at']
    assert pending['resolved_by'] is None


async def test_accept_report_hides_review_and_closes_others(
    client, admin, reported, venue_id
):
    first, second = reported['report_ids']

    r = await client.patch(
        f'/admin/reports/{first}',
        headers=admin['headers'],
        json={'decision': 'accepted'},
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['report']['id'] == first
    assert body['report']['status'] == 'accepted'
    assert body['report']['resolved_by'] == {
        'id': admin['id'],
        'display_name': admin['display_name'],
    }
    assert body['report']['resolved_at']
    assert body['review'] == {'id': reported['review_id'], 'status': 'hidden'}
    assert body['also_resolved_report_ids'] == [second]

    vid = await venue_id('Złoty Rożen')
    reviews = (await client.get(f'/venues/{vid}/reviews')).json()
    assert reviews['total'] == 0

    pending = (await client.get('/admin/reports', headers=admin['headers'])).json()
    assert pending['total'] == 0


async def test_reject_report_keeps_review(client, admin, reported):
    first, _ = reported['report_ids']

    r = await client.patch(
        f'/admin/reports/{first}',
        headers=admin['headers'],
        json={'decision': 'rejected'},
    )

    body = r.json()
    assert body['report']['status'] == 'rejected'
    assert body['review']['status'] == 'visible'
    assert body['also_resolved_report_ids'] == []
    pending = (await client.get('/admin/reports', headers=admin['headers'])).json()
    assert pending['total'] == 1


async def test_resolve_report_twice(client, admin, reported):
    url = f'/admin/reports/{reported["report_ids"][0]}'
    await client.patch(url, headers=admin['headers'], json={'decision': 'rejected'})

    r = await client.patch(url, headers=admin['headers'], json={'decision': 'accepted'})

    error = assert_error(r, 409, 'REPORT_ALREADY_RESOLVED')
    assert 'was already rejected' in error['message']


async def test_resolve_report_not_found(client, admin):
    r = await client.patch(
        '/admin/reports/99999', headers=admin['headers'], json={'decision': 'accepted'}
    )

    assert_error(r, 404, 'NOT_FOUND')


@pytest.mark.parametrize(
    'payload', [{}, {'decision': 'maybe'}, {'decision': 'accepted', 'x': 1}]
)
async def test_resolve_report_validation(client, admin, reported, payload):
    r = await client.patch(
        f'/admin/reports/{reported["report_ids"][0]}',
        headers=admin['headers'],
        json=payload,
    )

    assert_error(r, 422, 'VALIDATION_ERROR')


async def test_list_users(client, admin, user, owner, make_review, venue_id):
    await make_review(user, await venue_id('Rollo Bros'))

    r = await client.get('/admin/users', headers=admin['headers'])

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['total'] == 3
    by_id = {u['id']: u for u in body['items']}
    assert [u['id'] for u in body['items']] == [admin['id'], user['id'], owner['id']]
    assert by_id[user['id']]['review_count'] == 1
    assert by_id[user['id']]['owned_venue_ids'] == []
    assert by_id[owner['id']]['owned_venue_ids'] == [owner['venue_id']]
    assert by_id[owner['id']]['role'] == 'owner'


@pytest.mark.parametrize(
    'params, expected',
    [
        ({'role': 'owner'}, ['owner']),
        ({'role': 'admin'}, ['admin']),
        ({'is_active': False}, ['inactive']),
        ({'is_active': True}, ['admin', 'user', 'owner']),
        ({'q': 'NOBODY'}, []),
    ],
)
async def test_list_users_filters(
    client, admin, user, owner, make_user, params, expected
):
    accounts = {
        'admin': admin,
        'user': user,
        'owner': owner,
        'inactive': await make_user(is_active=False),
    }

    r = await client.get('/admin/users', headers=admin['headers'], params=params)

    body = r.json()
    assert [u['id'] for u in body['items']] == [accounts[k]['id'] for k in expected]
    assert body['total'] == len(expected)


async def test_list_users_search(client, admin, user):
    for q in (user['email'].upper(), user['display_name']):
        r = await client.get('/admin/users', headers=admin['headers'], params={'q': q})
        assert [u['id'] for u in r.json()['items']] == [user['id']]


async def test_list_users_pagination(client, admin, user, owner):
    r = await client.get(
        '/admin/users', headers=admin['headers'], params={'page': 2, 'page_size': 2}
    )

    body = r.json()
    assert body['total'] == 3
    assert [u['id'] for u in body['items']] == [owner['id']]


@pytest.mark.parametrize(
    'params', [{'page': 0}, {'page_size': 101}, {'role': 'root'}, {'q': ''}]
)
async def test_list_users_validation(client, admin, params):
    r = await client.get('/admin/users', headers=admin['headers'], params=params)

    assert_error(r, 422, 'VALIDATION_ERROR')


async def test_update_user_role(client, admin, user):
    r = await client.patch(
        f'/admin/users/{user["id"]}', headers=admin['headers'], json={'role': 'owner'}
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['id'] == user['id']
    assert body['role'] == 'owner'
    assert body['is_active'] is True
    assert body['updated_at']


async def test_deactivate_user_blocks_their_token(client, admin, user):
    r = await client.patch(
        f'/admin/users/{user["id"]}',
        headers=admin['headers'],
        json={'is_active': False},
    )

    assert r.json()['is_active'] is False
    assert r.json()['role'] == 'user'
    assert_error(
        await client.get('/users/me', headers=user['headers']), 403, 'ACCOUNT_INACTIVE'
    )


async def test_admin_cannot_change_self(client, admin):
    r = await client.patch(
        f'/admin/users/{admin["id"]}', headers=admin['headers'], json={'role': 'user'}
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == 'user_id'


async def test_update_user_not_found(client, admin):
    r = await client.patch(
        '/admin/users/99999', headers=admin['headers'], json={'is_active': False}
    )

    assert_error(r, 404, 'NOT_FOUND')


@pytest.mark.parametrize(
    'payload, message',
    [
        ({}, 'Provide at least one field to update.'),
        ({'role': None}, 'Field cannot be null.'),
        ({'is_active': None}, 'Field cannot be null.'),
        ({'role': 'root'}, "Input should be 'user', 'owner' or 'admin'"),
        ({'email': 'x@example.com'}, 'Extra inputs are not permitted'),
    ],
)
async def test_update_user_validation(client, admin, user, payload, message):
    r = await client.patch(
        f'/admin/users/{user["id"]}', headers=admin['headers'], json=payload
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['message'] == message


VENUE = {
    'name': '  Kebab E  ',
    'address': ' Kuźnicza 10 ',
    'latitude': '51.1124',
    'longitude': '17.0341',
}


async def test_add_venue(client, admin, city_id):
    wroclaw = await city_id('Wrocław')

    r = await client.post(
        '/admin/venues', headers=admin['headers'], json={**VENUE, 'city_id': wroclaw}
    )

    assert r.status_code == 201, r.text
    body = r.json()
    assert body['city'] == {'id': wroclaw, 'name': 'Wrocław'}
    assert body['name'] == 'Kebab E'
    assert body['address'] == 'Kuźnicza 10'
    assert body['latitude'] == 51.1124
    assert body['longitude'] == 17.0341
    assert body['kebab_index'] == 0
    assert body['review_count'] == 0
    assert body['has_enough_reviews'] is False

    details = await client.get(f'/venues/{body["id"]}')
    assert details.status_code == 200
    assert details.json()['opening_hours'] == []


async def test_add_venue_unknown_city(client, admin):
    r = await client.post(
        '/admin/venues', headers=admin['headers'], json={**VENUE, 'city_id': 9999}
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'] == [
        {'field': 'city_id', 'message': 'City 9999 does not exist.'}
    ]


@pytest.mark.parametrize(
    'override, field',
    [
        ({'latitude': 91}, 'latitude'),
        ({'longitude': -181}, 'longitude'),
        ({'latitude': '51.1234567'}, 'latitude'),
        ({'name': 'X'}, 'name'),
        ({'address': '  ab  '}, 'address'),
        ({'city_id': 0}, 'city_id'),
    ],
)
async def test_add_venue_validation(client, admin, override, field):
    r = await client.post(
        '/admin/venues',
        headers=admin['headers'],
        json={**VENUE, 'city_id': 1, **override},
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == field


async def test_list_venues_search(client, admin, venue_id):
    venue = await venue_id('Złoty Rożen')

    r = await client.get(
        '/admin/venues', headers=admin['headers'], params={'q': 'złoty'}
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['total'] == 1
    item = body['items'][0]
    assert item['id'] == venue
    assert item['city']['name'] == 'Wrocław'
    assert item['is_active'] is True

    by_address = await client.get(
        '/admin/venues', headers=admin['headers'], params={'q': item['address']}
    )
    assert venue in [v['id'] for v in by_address.json()['items']]


async def test_list_venues_includes_inactive(client, admin, venue_id):
    venue = await venue_id('Złoty Rożen')
    await client.patch(
        f'/admin/venues/{venue}', headers=admin['headers'], json={'is_active': False}
    )

    inactive = await client.get(
        '/admin/venues', headers=admin['headers'], params={'is_active': 'false'}
    )
    active = await client.get(
        '/admin/venues', headers=admin['headers'], params={'is_active': 'true'}
    )

    assert [v['id'] for v in inactive.json()['items']] == [venue]
    assert venue not in [v['id'] for v in active.json()['items']]


async def test_list_venues_pagination(client, admin):
    r = await client.get(
        '/admin/venues', headers=admin['headers'], params={'page_size': 2, 'page': 2}
    )

    body = r.json()
    assert body['page'] == 2
    assert len(body['items']) <= 2
    assert body['total'] >= 3


@pytest.mark.parametrize(
    'params', [{'q': ''}, {'page': 0}, {'page_size': 101}, {'is_active': 'x'}]
)
async def test_list_venues_validation(client, admin, params):
    r = await client.get('/admin/venues', headers=admin['headers'], params=params)

    assert_error(r, 422, 'VALIDATION_ERROR')


async def test_deactivate_and_reactivate_venue(client, admin, venue_id):
    venue = await venue_id('Złoty Rożen')
    url = f'/admin/venues/{venue}'

    r = await client.patch(url, headers=admin['headers'], json={'is_active': False})

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['id'] == venue
    assert body['name'] == 'Złoty Rożen'
    assert body['city']['name'] == 'Wrocław'
    assert body['is_active'] is False
    assert_error(await client.get(f'/venues/{venue}'), 404, 'NOT_FOUND')

    r = await client.patch(url, headers=admin['headers'], json={'is_active': True})

    assert r.json()['is_active'] is True
    assert (await client.get(f'/venues/{venue}')).status_code == 200


async def test_set_venue_active_not_found(client, admin):
    r = await client.patch(
        '/admin/venues/99999', headers=admin['headers'], json={'is_active': False}
    )

    assert_error(r, 404, 'NOT_FOUND')


@pytest.mark.parametrize(
    'payload',
    [{}, {'is_active': None}, {'is_active': False, 'name': 'X'}],
)
async def test_set_venue_active_validation(client, admin, venue_id, payload):
    venue = await venue_id('Złoty Rożen')
    r = await client.patch(
        f'/admin/venues/{venue}', headers=admin['headers'], json=payload
    )

    assert_error(r, 422, 'VALIDATION_ERROR')


async def test_add_venue_owner_promotes_user(client, admin, user, venue_id):
    vid = await venue_id('Rollo Bros')

    r = await client.post(
        '/admin/venue-owners',
        headers=admin['headers'],
        json={'user_id': user['id'], 'venue_id': vid},
    )

    assert r.status_code == 201, r.text
    body = r.json()
    assert body['user'] == {
        'id': user['id'],
        'display_name': user['display_name'],
        'role': 'owner',
    }
    assert body['venue'] == {'id': vid, 'name': 'Rollo Bros'}
    assert body['role_changed'] is True

    venues = await client.get('/users/me/venues', headers=user['headers'])
    assert [v['id'] for v in venues.json()['items']] == [vid]
    details = await client.get(f'/venues/{vid}', headers=user['headers'])
    assert details.json()['can_edit'] is True


async def test_add_venue_owner_keeps_admin_role(client, admin, make_user, venue_id):
    other_admin = await make_user('admin')

    r = await client.post(
        '/admin/venue-owners',
        headers=admin['headers'],
        json={'user_id': other_admin['id'], 'venue_id': await venue_id('Rollo Bros')},
    )

    assert r.json()['role_changed'] is False
    assert r.json()['user']['role'] == 'admin'


async def test_add_venue_owner_twice(client, admin, owner):
    r = await client.post(
        '/admin/venue-owners',
        headers=admin['headers'],
        json={'user_id': owner['id'], 'venue_id': owner['venue_id']},
    )

    assert_error(r, 409, 'OWNER_EXISTS')


async def test_add_venue_owner_after_removal_reactivates_link(client, admin, owner):
    await client.delete(
        f'/admin/venue-owners/{owner["link_id"]}', headers=admin['headers']
    )

    r = await client.post(
        '/admin/venue-owners',
        headers=admin['headers'],
        json={'user_id': owner['id'], 'venue_id': owner['venue_id']},
    )

    assert r.status_code == 201, r.text
    assert r.json()['id'] == owner['link_id']
    assert r.json()['role_changed'] is True


async def test_add_venue_owner_unknown_user(client, admin, make_user, venue_id):
    vid = await venue_id('Rollo Bros')
    inactive = await make_user(is_active=False)

    for user_id in (99999, inactive['id']):
        r = await client.post(
            '/admin/venue-owners',
            headers=admin['headers'],
            json={'user_id': user_id, 'venue_id': vid},
        )
        error = assert_error(r, 422, 'VALIDATION_ERROR')
        assert error['details'][0]['field'] == 'user_id'


async def test_add_venue_owner_unknown_venue(client, admin, user):
    r = await client.post(
        '/admin/venue-owners',
        headers=admin['headers'],
        json={'user_id': user['id'], 'venue_id': 99999},
    )

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['details'][0]['field'] == 'venue_id'


@pytest.mark.parametrize(
    'payload',
    [{}, {'user_id': 0, 'venue_id': 1}, {'user_id': 1, 'venue_id': 1, 'x': 1}],
)
async def test_add_venue_owner_validation(client, admin, payload):
    r = await client.post('/admin/venue-owners', headers=admin['headers'], json=payload)

    assert_error(r, 422, 'VALIDATION_ERROR')


async def _role(db, user_id):
    return await db.fetchval(
        'SELECT r.name FROM users u JOIN roles r ON r.id = u.role_id WHERE u.id = $1;',
        user_id,
    )


async def test_remove_last_venue_owner_resets_role(client, db, admin, owner):
    r = await client.delete(
        f'/admin/venue-owners/{owner["link_id"]}', headers=admin['headers']
    )

    assert r.status_code == 204
    assert r.content == b''
    assert await _role(db, owner['id']) == 'user'
    details = await client.get(f'/venues/{owner["venue_id"]}', headers=owner['headers'])
    assert details.json()['can_edit'] is False


async def test_remove_one_of_many_venues_keeps_owner_role(
    client, db, admin, owner, venue_id
):
    await client.post(
        '/admin/venue-owners',
        headers=admin['headers'],
        json={'user_id': owner['id'], 'venue_id': await venue_id('Rollo Bros')},
    )

    r = await client.delete(
        f'/admin/venue-owners/{owner["link_id"]}', headers=admin['headers']
    )

    assert r.status_code == 204
    assert await _role(db, owner['id']) == 'owner'


async def test_remove_venue_owner_not_found(client, admin, owner):
    url = f'/admin/venue-owners/{owner["link_id"]}'
    await client.delete(url, headers=admin['headers'])

    assert_error(await client.delete(url, headers=admin['headers']), 404, 'NOT_FOUND')
    assert_error(
        await client.delete('/admin/venue-owners/99999', headers=admin['headers']),
        404,
        'NOT_FOUND',
    )
