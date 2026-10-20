from __future__ import annotations
from typing import Literal

import json
import asyncpg
from utils import get_conn
from textwrap import dedent
from errors import ApiError
from datetime import datetime
from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr
from security import get_current_user, TokenUser


router = APIRouter(prefix='/users', tags=['users'])


class HomeCityOut(BaseModel):
    id: int
    name: str


class ProfileOut(BaseModel):
    home_city: HomeCityOut | None = None
    avatar_url: str | None = None
    bio: str | None = None


class StatsOut(BaseModel):
    review_count: int


class BadgeOut(BaseModel):
    id: int
    name: str
    description: str
    awarted_at: datetime


class MeOut(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    role: Literal['user', 'owner', 'admin']
    created_at: datetime
    profile: ProfileOut
    stats: StatsOut
    badges: list[BadgeOut]


@router.get('/me', response_model=MeOut)
async def me(
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    query = dedent("""
        SELECT json_build_object(
            'id',           u.id,
            'email',        u.email,
            'display_name', u.display_name,
            'role',         r.name,
            'created_at',   u.created_at,
            'profile', json_build_object(
                'home_city', CASE WHEN c.id IS NULL THEN NULL
                             ELSE json_build_object('id', c.id, 'name', c.name) END,
                'avatar_url', p.avatar_url,
                'bio',        p.bio
            ),
            'stats', json_build_object(
                'review_count', (SELECT count(*)
                                FROM reviews rv
                                WHERE rv.user_id = u.id AND rv.is_active)
            ),
            'badges', COALESCE(
                (SELECT json_agg(json_build_object(
                            'id',          b.id,
                            'name',        b.name,
                            'description', b.description,
                            'awarded_at',  ub.awarded_at
                        ) ORDER BY ub.awarded_at)
                FROM user_badges ub
                JOIN badges b ON b.id = ub.badge_id
                WHERE ub.user_id = u.id AND ub.is_active),
                '[]'::json
            )
        ) AS me
        FROM users u
        JOIN roles r ON r.id = u.role_id
        LEFT JOIN user_profiles p ON p.user_id = u.id
        LEFT JOIN cities c ON c.id = p.home_city_id
        WHERE u.id = $1;
    """)

    response = await conn.fetchval(query, user['id'])
    if response is None:
        raise ApiError(404, 'NOT_FOUND', 'User not found.')
    return json.loads(response)
