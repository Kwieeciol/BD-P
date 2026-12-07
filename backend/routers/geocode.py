from __future__ import annotations
from typing import Annotated

import re
import time
import httpx
import asyncio
import asyncpg
from decimal import Decimal
from pydantic import BaseModel
from utils import get_conn
from errors import ERROR_RESPONSES, ApiError, ErrorResponse
from fastapi import APIRouter, Depends, Query
from security import TokenUser, get_current_user

router = APIRouter(prefix='/geocode', tags=['geocode'])

NOMINATIM_URL = 'https://nominatim.openstreetmap.org/search'
USER_AGENT = 'KebabIndex/1.0 (student project)'

STREET_PREFIX = re.compile(r'^(ul\.|ulica)\s*', re.IGNORECASE)

_lock = asyncio.Lock()
_last_request = 0.0


async def nominatim_search(query: str) -> list[dict]:
    global _last_request
    async with _lock:
        wait = 1 - (time.monotonic() - _last_request)
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                r = await client.get(
                    NOMINATIM_URL,
                    params={
                        'q': query,
                        'format': 'jsonv2',
                        'limit': 1,
                        'countrycodes': 'pl',
                    },
                    headers={'User-Agent': USER_AGENT, 'Accept-Language': 'pl'},
                )
            r.raise_for_status()
            return r.json()
        except httpx.HTTPError:
            raise ApiError(
                503, 'GEOCODER_UNAVAILABLE', 'Geocoding service is unavailable.'
            ) from None
        finally:
            _last_request = time.monotonic()


def get_search():
    return nominatim_search


class GeocodeOut(BaseModel):
    latitude: Decimal
    longitude: Decimal
    display_name: str


@router.get(
    '',
    response_model=GeocodeOut,
    responses={
        401: ERROR_RESPONSES[401],
        404: ERROR_RESPONSES[404],
        422: ERROR_RESPONSES[422],
        503: {'model': ErrorResponse, 'description': 'Geocoder unavailable'},
    },
)
async def geocode(
    address: Annotated[str, Query(min_length=3, max_length=255)],
    city_id: Annotated[int, Query(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
    search=Depends(get_search),
):
    city = await conn.fetchval(
        'SELECT name FROM cities WHERE id = $1 AND is_active;', city_id
    )
    if city is None:
        raise ApiError(
            422,
            'VALIDATION_ERROR',
            'Query parameters are invalid.',
            [{'field': 'city_id', 'message': f'City {city_id} does not exist.'}],
        )

    street = STREET_PREFIX.sub('', address.strip())
    results = await search(f'{street}, {city}')
    if not results:
        raise ApiError(404, 'ADDRESS_NOT_FOUND', f'Address {address!r} not found.')
    best = results[0]
    return GeocodeOut(
        latitude=round(Decimal(best['lat']), 6),
        longitude=round(Decimal(best['lon']), 6),
        display_name=best['display_name'],
    )
