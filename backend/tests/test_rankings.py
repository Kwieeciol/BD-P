import pytest

from tests.helpers import assert_error


@pytest.fixture
async def ranked(make_user, make_review, venue_id, city_id):
    """Two Wrocław venues with 5 reviews each; the rest stay unranked."""
    best = await venue_id('Złoty Rożen')
    good = await venue_id('Sos i Mięso')
    for _ in range(5):
        author = await make_user()
        await make_review(author, best, (5, 5, 5, 5, 4))
        await make_review(author, good, (2, 4, 3, 3, 3))
    # Not enough reviews to be ranked, even though the scores are perfect.
    await make_review(await make_user(), await venue_id('Rollo Bros'))
    return {'city': await city_id('Wrocław'), 'best': best, 'good': good}


async def test_city_ranking(client, ranked):
    r = await client.get('/rankings', params={'city_id': ranked['city']})

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['city']['name'] == 'Wrocław'
    assert body['min_reviews'] == 5
    assert body['total'] == 5
    first, second, *rest = body['items']
    assert (first['rank'], first['venue']['id'], first['kebab_index']) == (
        1,
        ranked['best'],
        95,
    )
    assert (second['rank'], second['venue']['id'], second['kebab_index']) == (
        2,
        ranked['good'],
        50,
    )
    assert first['has_enough_reviews'] is True
    assert {item['rank'] for item in rest} == {3}
    assert all(item['kebab_index'] == 0 for item in rest)
    assert rest[0]['venue']['name'] == 'Rollo Bros'


async def test_city_ranking_only_ranked(client, ranked):
    r = await client.get(
        '/rankings', params={'city_id': ranked['city'], 'include_unranked': False}
    )

    body = r.json()
    assert body['total'] == 2
    assert [i['venue']['id'] for i in body['items']] == [ranked['best'], ranked['good']]


async def test_city_ranking_pagination(client, ranked):
    r = await client.get(
        '/rankings', params={'city_id': ranked['city'], 'page': 2, 'page_size': 2}
    )

    body = r.json()
    assert body['total'] == 5
    assert [i['rank'] for i in body['items']] == [3, 3]


async def test_city_ranking_city_without_reviews(client, city_id):
    r = await client.get('/rankings', params={'city_id': await city_id('Gdańsk')})

    body = r.json()
    assert body['total'] == 1
    assert body['items'][0]['has_enough_reviews'] is False


async def test_city_ranking_city_not_found(client):
    assert_error(
        await client.get('/rankings', params={'city_id': 9999}), 404, 'NOT_FOUND'
    )


async def test_city_ranking_requires_city(client):
    assert_error(await client.get('/rankings'), 422, 'VALIDATION_ERROR')


async def test_category_ranking(client, ranked):
    r = await client.get(
        '/rankings/categories/sauce', params={'city_id': ranked['city']}
    )

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['category'] == {'key': 'sauce', 'name': 'sos'}
    assert body['total'] == 2
    assert [i['venue']['id'] for i in body['items']] == [ranked['best'], ranked['good']]
    assert body['items'][0]['category_average'] == 5.0
    assert body['items'][0]['category_index'] == 100
    assert body['items'][1]['category_average'] == 2.0
    assert body['items'][1]['category_index'] == 25
    assert body['items'][1]['review_count'] == 5


async def test_category_ranking_other_category(client, ranked):
    r = await client.get(
        '/rankings/categories/meat', params={'city_id': ranked['city']}
    )

    body = r.json()
    assert body['category']['name'] == 'mięso'
    assert [i['category_average'] for i in body['items']] == [5.0, 4.0]


async def test_category_ranking_pagination(client, ranked):
    r = await client.get(
        '/rankings/categories/survival',
        params={'city_id': ranked['city'], 'page': 2, 'page_size': 1},
    )

    body = r.json()
    assert body['total'] == 2
    assert [i['venue']['id'] for i in body['items']] == [ranked['good']]


async def test_category_ranking_empty(client, city_id):
    r = await client.get(
        '/rankings/categories/portion', params={'city_id': await city_id('Gdańsk')}
    )

    assert r.status_code == 200
    assert r.json()['items'] == []
    assert r.json()['total'] == 0


async def test_category_ranking_unknown_category(client, city_id):
    r = await client.get(
        '/rankings/categories/vibes', params={'city_id': await city_id('Wrocław')}
    )

    error = assert_error(r, 404, 'NOT_FOUND')
    assert 'sauce, meat, portion, cleanliness, survival' in error['message']


async def test_category_ranking_city_not_found(client):
    r = await client.get('/rankings/categories/sauce', params={'city_id': 9999})

    assert_error(r, 404, 'NOT_FOUND')


@pytest.mark.parametrize(
    'params',
    [{'city_id': 0}, {'city_id': 1, 'page': 0}, {'city_id': 1, 'page_size': 101}],
)
async def test_category_ranking_validation(client, params):
    r = await client.get('/rankings/categories/sauce', params=params)

    assert_error(r, 422, 'VALIDATION_ERROR')
