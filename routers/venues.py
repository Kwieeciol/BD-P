from __future__ import annotations
from typing import Annotated, Literal

import json
import asyncpg
from textwrap import dedent
from pydantic import BaseModel
from errors import ERROR_RESPONSES
from datetime import datetime, timezone
from fastapi import APIRouter, Query, Depends
from utils import get_conn, PaginationResponse

router = APIRouter(prefix='/venues', tags=['venues'])


class _VenueCity(BaseModel):
    id: int
    name: str


class _VenueItem(BaseModel):
    id: int
    name: str
    city: _VenueCity
    kebab_index: int
    review_count: int
    has_enough_reviews: bool


class GetVenuesOut(PaginationResponse):
    items: list[_VenueItem]


@router.get('', response_model=GetVenuesOut, responses={422: ERROR_RESPONSES[422]})
async def get_venues(
    city_id: int,
    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    page: int = 1,
    page_size: int = 20,
    conn: asyncpg.Connection = Depends(get_conn),
):
    offset = (page - 1) * page_size
    query = dedent("""
        SELECT
            json_build_object(
                'items', COALESCE(json_agg(json_build_object(
                    'id', v.id,
                    'name', v.name,
                    'address', v.address,
                    'city', json_build_object(
                        'id', c.id, 'name', c.name
                    ),
                    'kebab_index', COALESCE(vs.kebab_index, 0),
                    'review_count', COALESCE(vs.review_count, 0),
                    'has_enough_reviews', review_count >= 5
                )), '[]'::json),
                'page', $3::int,
                'page_size', $4::int,
                'total', (
                    SELECT COUNT(*) FROM venues v
                    WHERE v.city_id = $1 AND v.is_active
                    AND ($2::text IS NULL OR v.name ILIKE '%' || $2 || '%')
                )
            )
        FROM v_venue_scores vs
        JOIN venues v ON vs.venue_id = v.id
        JOIN cities c ON vs.city_id = c.id
        WHERE vs.city_id = $1
            AND v.is_active
            AND ($2::text IS NULL OR v.name ILIKE '%' || $2 || '%')
        LIMIT $4 OFFSET $5;
    """)

    data = await conn.fetchval(query, city_id, q, page, page_size, offset)
    return json.loads(data)


class _OpenNowVenue(BaseModel):
    id: int
    name: str
    address: str
    latitude: float
    longitude: float
    distance_m: float
    kebab_index: int
    has_enough_reviews: bool
    open_until: str
    closes_after_midnight: bool


class _Origin(BaseModel):
    lat: float
    lng: float


class OpenNowVenueOut(PaginationResponse):
    at: datetime
    origin: _Origin
    radius_km: float
    items: list[_OpenNowVenue]


@router.get(
    '/open-now', response_model=OpenNowVenueOut, responses={422: ERROR_RESPONSES[422]}
)
async def open_now(
    lat: Annotated[float, Query(ge=-90, le=90)],
    lng: Annotated[float, Query(ge=-180, le=180)],
    radius_km: Annotated[float, Query(gt=0, le=50)] = 2,
    sort: Literal['distance', 'name', 'rating'] = 'distance',
    page: int = 1,
    page_size: int = 20,
    at: datetime | None = None,
    conn: asyncpg.Connection = Depends(get_conn),
):
    if at is None:
        at = datetime.now(timezone.utc)
    elif at.tzinfo is None:
        at = at.replace(tzinfo=timezone.utc)
    query = dedent("""
        WITH candidates AS (
            SELECT v.id, v.name, v.address, v.latitude, v.longitude,
                distance_m($1::float8, $2::float8, v.latitude, v.longitude) AS distance_m,
                CASE WHEN s.review_count >= 5 THEN s.kebab_index END AS kebab_index,
                s.review_count >= 5 AS has_enough_reviews,
                o.close_time, o.closes_after_midnight
            FROM venues_open_at($5::timestamptz) o
            JOIN venues v ON v.id = o.venue_id
            JOIN v_venue_scores s ON s.venue_id = v.id
            WHERE v.is_active
            AND distance_m($1::float8, $2::float8, v.latitude, v.longitude) <= $3::float8 * 1000
        ),
        page AS (
            SELECT * FROM candidates
            ORDER BY CASE WHEN $4::text = 'score' THEN kebab_index END DESC NULLS LAST,
                    distance_m, id
            LIMIT $7::int OFFSET ($6::int - 1) * $7::int
        )
        SELECT json_build_object(
            'at', $5::timestamptz,
            'origin', json_build_object('lat', $1::float8, 'lng', $2::float8),
            'radius_km', $3::float8,
            'items', COALESCE((
                SELECT json_agg(json_build_object(
                    'id', p.id, 'name', p.name, 'address', p.address,
                    'latitude', p.latitude, 'longitude', p.longitude,
                    'distance_m', p.distance_m,
                    'kebab_index', COALESCE(p.kebab_index, 0),
                    'has_enough_reviews', p.has_enough_reviews,
                    'open_until', to_char(p.close_time, 'HH24:MI'),
                    'closes_after_midnight', p.closes_after_midnight
                ) ORDER BY CASE WHEN $4::text = 'score' THEN p.kebab_index END DESC NULLS LAST,
                        p.distance_m, p.id)
                FROM page p), '[]'::json),
            'page', $6::int,
            'page_size', $7::int,
            'total', (SELECT count(*) FROM candidates)
        );
    """)

    data = await conn.fetchval(query, lat, lng, radius_km, sort, at, page, page_size)
    return json.loads(data)
