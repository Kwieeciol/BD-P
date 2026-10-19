from __future__ import annotations
from typing import cast

import asyncpg
from utils import get_conn
from datetime import datetime
from security import hash_password
from errors import ApiError, ERROR_RESPONSES
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, EmailStr, Field

router = APIRouter(prefix='/auth', tags=['auth'])


class RegisterPayload(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=3, max_length=50, pattern=r'^[A-Za-z0-9_]+$')


class UserOut(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    role: str
    is_active: bool
    created_at: datetime


UNIQUE_ERRORS = {
    'users_email_key': (
        'EMAIL_TAKEN',
        'An account with this email already exists.',
        'email',
    ),
    'users_display_name_key': (
        'DISPLAY_NAME_TAKEN',
        'This display name is taken.',
        'display_name',
    ),
}


@router.post(
    '/register',
    status_code=status.HTTP_201_CREATED,
    response_model=UserOut,
    responses={409: ERROR_RESPONSES[409], 422: ERROR_RESPONSES[422]},
)
async def register(
    payload: RegisterPayload, conn: asyncpg.Connection = Depends(get_conn)
):
    query = (
        'INSERT INTO users (role_id, email, password_hash, display_name) '
        "VALUES ((SELECT id FROM roles WHERE name = 'user'), "
        '$1, $2, $3) RETURNING *;'
    )

    try:
        async with conn.transaction():
            user = await conn.fetchrow(
                query,
                payload.email.lower(),
                hash_password(payload.password),
                payload.display_name,
            )
            await conn.execute(
                'INSERT INTO user_profiles (user_id) VALUES ($1);', user['id']
            )  # type: ignore
    except asyncpg.UniqueViolationError as e:
        code, message, field = UNIQUE_ERRORS.get(
            cast(str, e.constraint_name),
            ('CONFLICT', 'Account already exists.', 'email'),
        )
        raise ApiError(
            409, code, message, [{'field': field, 'message': 'Already registered.'}]
        )

    return {**dict(user), 'role': 'user'}  # type: ignore
