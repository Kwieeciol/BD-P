from __future__ import annotations
from typing import Annotated

import asyncpg
from utils import get_conn
from textwrap import dedent
from datetime import datetime
from errors import ERROR_RESPONSES, ApiError
from fastapi import APIRouter, Path, Depends
from security import get_current_user, TokenUser
from pydantic import BaseModel, Field, field_validator

router = APIRouter(prefix='/reviews', tags=['reviews'])


@router.delete(
    '/{review_id}',
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        422: ERROR_RESPONSES[422],
    },
)
async def delete_review(
    review_id: Annotated[int, Path(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    status = await conn.fetchval(
        'SELECT delete_review($1::int, $2::int)', review_id, user['id']
    )

    if status == 'not_found':
        raise ApiError(404, 'NOT_FOUND', f'Review {review_id} not found.')
    if status == 'forbidden':
        raise ApiError(403, 'FORBIDDEN', 'You can only delete your own reviews.')


class ReportCreate(BaseModel):
    model_config = {'extra': 'forbid'}

    reason: str = Field(min_length=10, max_length=500)

    @field_validator('reason')
    @classmethod
    def strip_reason(cls, v):
        return v.strip() if isinstance(v, str) else v


class ReportOut(BaseModel):
    id: int
    review_id: int
    reason: str
    status: str
    created_at: datetime


@router.post(
    '/{review_id}/reports',
    status_code=201,
    response_model=ReportOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        409: ERROR_RESPONSES[409],
        422: ERROR_RESPONSES[422],
    },
)
async def report_review(
    payload: ReportCreate,
    review_id: Annotated[int, Path(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    async with conn.transaction():
        author_id = await conn.fetchval(
            (
                'SELECT user_id FROM reviews '
                "WHERE id = $1 AND is_active AND status = 'visible'"
            ),
            int(review_id),
        )
        print(author_id, 'test')

        if author_id is None:
            raise ApiError(404, 'NOT_FOUND', f'Review {review_id} not found.')
        if author_id == user['id']:
            raise ApiError(403, 'FORBIDDEN', 'You cannot report your own review.')

        try:
            report = await conn.fetchrow(
                dedent("""
                INSERT INTO reports (review_id, reporter_id, reason)
                VALUES ($1::int, $2::int, $3::text)
                RETURNING id, review_id, reason, status, created_at;
            """),
                review_id,
                user['id'],
                payload.reason,
            )
        except asyncpg.UniqueViolationError as e:
            raise ApiError(
                409, 'REPORT_EXISTS', 'You have already reported this review.'
            ) from e

        if report is None:
            raise ApiError(404, 'NOT_FOUND', f'Review {review_id} not found.')
        return dict(report)
