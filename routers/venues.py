from __future__ import annotations
from typing import Annotated

import json
import asyncpg
from textwrap import dedent
from pydantic import BaseModel
from errors import ERROR_RESPONSES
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
