import pytest
from fastapi.testclient import TestClient

from server import DOCS, app
from tests.helpers import assert_error


def test_lifespan_creates_pool_and_serves_requests(database):
    with TestClient(app) as c:
        assert app.state.pool is not None
        r = c.get('/cities')

    assert r.status_code == 200
    assert r.json()['total'] == 6


def test_docs_page_offers_both_languages():
    with TestClient(app) as c:
        r = c.get('/docs')

    assert r.status_code == 200
    assert 'text/html' in r.headers['content-type']
    assert '/openapi.json' in r.text
    assert '/openapi.en.json' in r.text


def test_openapi_includes_endpoint_docs():
    schema = app.openapi()

    register = schema['paths']['/auth/register']['post']
    assert register['summary'] == 'Załóż konto'
    assert app.openapi() is schema


def test_openapi_in_english():
    with TestClient(app) as c:
        r = c.get('/openapi.en.json')

    register = r.json()['paths']['/auth/register']['post']
    assert register['summary'] == 'Register a new account'


@pytest.mark.parametrize('lang', DOCS)
def test_docs_cover_every_endpoint(lang):
    routes = {
        f'{method.upper()} {path}'
        for path, operations in app.openapi()['paths'].items()
        for method in operations
    }

    assert set(DOCS[lang]['endpoints']) == routes


def test_docs_translations_match():
    pl, en = DOCS['pl'], DOCS['en']

    assert [t['name'] for t in pl['openapi_tags']] == [
        t['name'] for t in en['openapi_tags']
    ]
    for key, docs in pl['endpoints'].items():
        assert docs.keys() == en['endpoints'][key].keys(), key


async def test_cities(client):
    r = await client.get('/cities')

    assert r.status_code == 200, r.text
    body = r.json()
    assert body['total'] == 6
    assert body['page'] == 1
    assert body['page_size'] == 20
    names = [c['name'] for c in body['items']]
    assert names == sorted(names)
    wroclaw = next(c for c in body['items'] if c['name'] == 'Wrocław')
    assert wroclaw == {**wroclaw, 'voivodeship': 'dolnośląskie', 'count': 5}


async def test_cities_search(client):
    r = await client.get('/cities', params={'q': 'kRa'})

    body = r.json()
    assert body['total'] == 1
    assert [c['name'] for c in body['items']] == ['Kraków']


async def test_cities_pagination(client):
    first = (await client.get('/cities', params={'page_size': 4})).json()
    second = (await client.get('/cities', params={'page': 2, 'page_size': 4})).json()

    assert len(first['items']) == 4
    assert len(second['items']) == 2
    assert second['total'] == 6
    assert {c['id'] for c in first['items']}.isdisjoint(
        c['id'] for c in second['items']
    )


async def test_cities_hides_inactive(client, db):
    await db.execute("UPDATE cities SET is_active = false WHERE name = 'Gdańsk';")

    r = await client.get('/cities')

    assert r.json()['total'] == 5


async def test_cities_query_validation(client):
    r = await client.get('/cities', params={'q': 'x' * 101})

    error = assert_error(r, 422, 'VALIDATION_ERROR')
    assert error['message'] == 'Query parameters is invalid.'
    assert error['details'][0]['field'] == 'q'
