import pytest

from errors import ApiError
from server import app
from routers.geocode import get_search
from tests.helpers import assert_error

RYNEK = {
    'lat': '51.1100000',
    'lon': '17.0320000',
    'display_name': 'Rynek, Wrocław, województwo dolnośląskie, Polska',
}


@pytest.fixture
def searches(client):
    queries: list[str] = []
    results: list[dict] = [RYNEK]

    async def fake_search(query: str) -> list[dict]:
        queries.append(query)
        return results

    app.dependency_overrides[get_search] = lambda: fake_search
    return queries, results


async def test_geocode_address_in_city(client, user, city_id, searches):
    queries, _ = searches

    r = await client.get(
        '/geocode',
        headers=user['headers'],
        params={'address': ' Rynek 1 ', 'city_id': await city_id('Wrocław')},
    )

    assert r.status_code == 200, r.text
    assert r.json() == {
        'latitude': '51.110000',
        'longitude': '17.032000',
        'display_name': RYNEK['display_name'],
    }
    assert queries == ['Rynek 1, Wrocław']


@pytest.mark.parametrize(
    'address', ['ul. Kuźnicza 10', 'UL.Kuźnicza 10', 'ulica Kuźnicza 10']
)
async def test_geocode_drops_street_prefix(client, user, city_id, searches, address):
    queries, _ = searches

    await client.get(
        '/geocode',
        headers=user['headers'],
        params={'address': address, 'city_id': await city_id('Wrocław')},
    )

    assert queries == ['Kuźnicza 10, Wrocław']


async def test_geocode_address_not_found(client, user, city_id, searches):
    _, results = searches
    results.clear()

    r = await client.get(
        '/geocode',
        headers=user['headers'],
        params={'address': 'Nieistniejąca 999', 'city_id': await city_id('Wrocław')},
    )

    assert_error(r, 404, 'ADDRESS_NOT_FOUND')


async def test_geocode_unknown_city(client, user, searches):
    queries, _ = searches

    r = await client.get(
        '/geocode',
        headers=user['headers'],
        params={'address': 'Rynek 1', 'city_id': 99999},
    )

    body = assert_error(r, 422, 'VALIDATION_ERROR')
    assert body['details'][0]['field'] == 'city_id'
    assert queries == []


async def test_geocode_requires_login(client, searches):
    r = await client.get('/geocode', params={'address': 'Rynek 1', 'city_id': 1})

    assert_error(r, 401, 'UNAUTHORIZED')


@pytest.mark.parametrize('address', ['', 'ab', 'x' * 256])
async def test_geocode_invalid_address(client, user, searches, address):
    r = await client.get(
        '/geocode', headers=user['headers'], params={'address': address, 'city_id': 1}
    )

    body = assert_error(r, 422, 'VALIDATION_ERROR')
    assert body['details'][0]['field'] == 'address'


async def test_geocode_service_unavailable(client, user, city_id):
    async def failing_search(query: str) -> list[dict]:
        raise ApiError(503, 'GEOCODER_UNAVAILABLE', 'Geocoding service is unavailable.')

    app.dependency_overrides[get_search] = lambda: failing_search

    r = await client.get(
        '/geocode',
        headers=user['headers'],
        params={'address': 'Rynek 1', 'city_id': await city_id('Wrocław')},
    )

    assert_error(r, 503, 'GEOCODER_UNAVAILABLE')
