from __future__ import annotations
from typing import Annotated

import asyncpg
from utils import get_conn
from errors import ERROR_RESPONSES, ApiError
from fastapi import APIRouter, Path, Depends
from security import get_current_user, TokenUser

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
