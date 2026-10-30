from __future__ import annotations
from typing import Literal, Annotated

import json
import asyncpg

from textwrap import dedent
from datetime import datetime
from pydantic import BaseModel
from fastapi import APIRouter, Depends, Path
from errors import ERROR_RESPONSES, ApiError
from utils import PaginationResponse, get_conn
from security import require_admin, TokenUser

router = APIRouter(prefix='/admin', tags=['admin'])


class _Author(BaseModel):
    id: int
    display_name: str


class _Venue(BaseModel):
    id: int
    name: str


class _Review(BaseModel):
    id: int
    status: str
    comment: str | None
    author: _Author
    venue: _Venue


class _ReportOut(BaseModel):
    id: int
    status: str
    reason: str
    created_at: datetime
    reporter: _Author
    review: _Review
    report_count_for_review: int
    resolved_by: int | None
    resolved_at: datetime | None


class ReportOut(PaginationResponse):
    items: list[_ReportOut]


@router.get(
    '/reports',
    response_model=ReportOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        422: ERROR_RESPONSES[422],
    },
)
async def get_reports(
    status: Literal['pending', 'accepted', 'rejected', 'all'] = 'pending',
    page: int = 1,
    page_size: int = 20,
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(require_admin),
):
    query = dedent("""
        WITH filtered AS (
            SELECT p.*,
                ROW_NUMBER() OVER (ORDER BY p.created_at, p.id) AS pos
            FROM reports p
            WHERE p.is_active
            AND ($1::text = 'all' OR p.status = $1::text)
        )
        SELECT json_build_object(
            'items', COALESCE((
                SELECT json_agg(json_build_object(
                    'id',         f.id,
                    'status',     f.status,
                    'reason',     f.reason,
                    'created_at', f.created_at,
                    'reporter',   json_build_object('id', rep.id, 'display_name', rep.display_name),
                    'review', json_build_object(
                        'id',      r.id,
                        'status',  r.status,
                        'comment', r.comment,
                        'author',  json_build_object('id', au.id, 'display_name', au.display_name),
                        'venue',   json_build_object('id', v.id, 'name', v.name)
                    ),
                    'report_count_for_review', (
                        SELECT count(*) FROM reports p2
                        WHERE p2.review_id = f.review_id AND p2.status = 'pending' AND p2.is_active
                    ),
                    'resolved_by', CASE WHEN adm.id IS NOT NULL
                                        THEN json_build_object('id', adm.id, 'display_name', adm.display_name) END,
                    'resolved_at', f.resolved_at
                ) ORDER BY f.pos)
                FROM filtered f
                JOIN users rep   ON rep.id = f.reporter_id
                JOIN reviews r   ON r.id = f.review_id
                JOIN users au    ON au.id = r.user_id
                JOIN venues v    ON v.id = r.venue_id
                LEFT JOIN users adm ON adm.id = f.resolved_by
                WHERE f.pos > ($2::int - 1) * $3::int AND f.pos <= $2::int * $3::int
            ), '[]'::json),
            'page',      $2::int,
            'page_size', $3::int,
            'total',     (SELECT count(*) FROM filtered)
        );
    """)

    data = await conn.fetchval(query, status, page, page_size)
    if data is None:
        raise ApiError(404, 'NOT_FOUND', 'Reports not found.')
    return json.loads(data)


class ReportDecision(BaseModel):
    model_config = {'extra': 'forbid'}

    decision: Literal['accepted', 'rejected']


class ResolvedReportOut(BaseModel):
    id: int
    status: str
    resolved_by: _Author
    resolved_at: datetime


class ReviewStatusOut(BaseModel):
    id: int
    status: str


class ResolveReportOut(BaseModel):
    report: ResolvedReportOut
    review: ReviewStatusOut
    also_resolved_report_ids: list[int]


@router.patch(
    '/reports/{report_id}',
    response_model=ResolveReportOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        409: ERROR_RESPONSES[409],
        422: ERROR_RESPONSES[422],
    },
)
async def resolve_report(
    payload: ReportDecision,
    report_id: Annotated[int, Path(ge=1)],
    user: TokenUser = Depends(require_admin),
    conn: asyncpg.Connection = Depends(get_conn),
):
    result = await conn.fetchrow(
        'SELECT * FROM resolve_report($1::int, $2::int, $3::text);',
        report_id,
        user['id'],
        payload.decision,
    )

    if result is None or result['status'] == 'not_found':
        raise ApiError(404, 'NOT_FOUND', f'Report {report_id} not found.')
    if result['status'] == 'already_resolved':
        info = json.loads(result['data'])
        raise ApiError(
            409,
            'REPORT_ALREADY_RESOLVED',
            f'Report {report_id} was already {info["status"]} on {info["resolved_at"]}.',
        )
    return json.loads(result['data'])
