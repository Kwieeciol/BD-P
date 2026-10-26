from __future__ import annotations

import json
import asyncpg

from textwrap import dedent
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from utils import get_conn, PaginationResponse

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


@router.get('', response_model=RankingsOut)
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
    return json.loads(data)
