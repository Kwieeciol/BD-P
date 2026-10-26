from __future__ import annotations
from typing import Annotated

import json
import asyncpg

from textwrap import dedent
from pydantic import BaseModel
from errors import ERROR_RESPONSES, ApiError
from utils import get_conn, PaginationResponse
from fastapi import APIRouter, Depends, Path, Query

router = APIRouter(prefix='/rankings', tags=['rankings'])


class _CityOut(BaseModel):
    id: int
    name: str


class _VenueOut(BaseModel):
    id: int
    name: str
    address: str


class _ItemOut(BaseModel):
    rank: int
    venue: _VenueOut
    kebab_index: int
    review_count: int
    has_enough_reviews: bool


class RankingsOut(PaginationResponse):
    min_reviews: int
    city: _CityOut
    items: list[_ItemOut]


@router.get(
    '',
    response_model=RankingsOut,
    responses={422: ERROR_RESPONSES[422], 404: ERROR_RESPONSES[404]},
)
async def get_rankings(
    city_id: int,
    include_unranked: bool = True,
    page: int = 1,
    page_size: int = 20,
    conn: asyncpg.Connection = Depends(get_conn),
):
    query = dedent("""
        SELECT json_build_object(
            'city', json_build_object('id', c.id, 'name', c.name),
            'min_reviews', 5,
            'items', COALESCE((
                SELECT json_agg(json_build_object(
                    'rank', r.rank,
                    'venue', json_build_object('id', r.venue_id, 'name', r.name, 'address', r.address),
                    'kebab_index', r.kebab_index,
                    'review_count', r.review_count,
                    'has_enough_reviews', r.has_enough_reviews
                ) ORDER BY r.rank, r.review_count DESC, r.name, r.venue_id)
                FROM (
                    SELECT * FROM v_city_ranking
                    WHERE city_id = c.id AND ($2::bool OR has_enough_reviews)
                    ORDER BY rank, review_count DESC, name, venue_id
                    LIMIT $4::int OFFSET ($3::int - 1) * $4::int
                ) r
            ), '[]'::json),
            'page', $3::int,
            'page_size', $4::int,
            'total', (SELECT count(*) FROM v_city_ranking
                    WHERE city_id = c.id AND ($2::bool OR has_enough_reviews))
        )
        FROM cities c
        WHERE c.id = $1::int AND c.is_active;
    """)

    data = await conn.fetchval(query, city_id, include_unranked, page, page_size)
    if data is None:
        raise ApiError(404, 'NOT_FOUND', f'City {city_id} not found.')
    return json.loads(data)


class _CategoryOut(BaseModel):
    key: str
    name: str


class _RankingVenueOut(BaseModel):
    id: int
    name: str
    address: str


class _CategoryRankingItemOut(BaseModel):
    rank: int
    venue: _RankingVenueOut
    category_average: float
    category_index: int
    review_count: int


class CategoryRankingOut(BaseModel):
    city: _CityOut
    category: _CategoryOut
    min_reviews: int
    items: list[_CategoryRankingItemOut]
    page: int
    page_size: int
    total: int


CATEGORY_NAMES = {
    'sauce': 'sos',
    'meat': 'mięso',
    'portion': 'porcja',
    'cleanliness': 'czystość',
    'survival': 'przeżywalność',
}


@router.get(
    '/categories/{category}',
    response_model=CategoryRankingOut,
    responses={404: ERROR_RESPONSES[404], 422: ERROR_RESPONSES[422]},
)
async def get_category_ranking(
    category: Annotated[
        str, Path(description='sauce, meat, portion, cleanliness lub survival')
    ],
    city_id: Annotated[int, Query(ge=1)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    conn: asyncpg.Connection = Depends(get_conn),
):
    category_name = CATEGORY_NAMES.get(category)
    if category_name is None:
        raise ApiError(
            404,
            'NOT_FOUND',
            f"Unknown category '{category}'. Use one of: {', '.join(CATEGORY_NAMES)}.",
        )

    query = dedent("""
        SELECT json_build_object(
            'city', json_build_object('id', c.id, 'name', c.name),
            'category', json_build_object('key', $3::text, 'name', rc.name),
            'min_reviews', 5,
            'items', COALESCE((
                SELECT json_agg(json_build_object(
                    'rank', r.rank,
                    'venue', json_build_object('id', r.venue_id, 'name', r.name, 'address', r.address),
                    'category_average', r.category_average,
                    'category_index', r.category_index,
                    'review_count', r.review_count
                ) ORDER BY r.rank, r.review_count DESC, r.name, r.venue_id)
                FROM (
                    SELECT * FROM v_category_ranking
                    WHERE city_id = c.id AND category_id = rc.id
                    ORDER BY rank, review_count DESC, name, venue_id
                    LIMIT $5::int OFFSET ($4::int - 1) * $5::int
                ) r
            ), '[]'::json),
            'page', $4::int,
            'page_size', $5::int,
            'total', (SELECT count(*) FROM v_category_ranking
                    WHERE city_id = c.id AND category_id = rc.id)
        )
        FROM cities c
        JOIN rating_categories rc ON rc.name = $2::text AND rc.is_active
        WHERE c.id = $1::int AND c.is_active;
    """)
    data = await conn.fetchval(
        query,
        city_id,
        category_name,
        category,
        page,
        page_size,
    )
    if data is None:
        raise ApiError(404, 'NOT_FOUND', f'City {city_id} not found.')
    return json.loads(data)
