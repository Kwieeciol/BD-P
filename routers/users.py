from __future__ import annotations
from typing import Literal

import json
import asyncpg
from utils import get_conn
from textwrap import dedent
from datetime import datetime
from fastapi import APIRouter, Depends
from errors import ApiError, ERROR_RESPONSES
from security import get_current_user, TokenUser
from pydantic import BaseModel, EmailStr, Field, field_validator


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


@router.get('/me', response_model=MeOut, responses={404: ERROR_RESPONSES[404]})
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


class ProfilePatch(BaseModel):
    model_config = {'extra': 'forbid'}

    home_city_id: int | None = Field(default=None, ge=1)
    avatar_url: str | None = Field(default=None, max_length=500, pattern=r'^https?://')
    bio: str | None = Field(default=None, max_length=500)

    @field_validator('bio', 'avatar_url')
    @classmethod
    def empty_to_none(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        return v or None


class ProfileUpdateOut(ProfileOut):
    updated_at: datetime


PROFILE_COLUMNS = ('home_city_id', 'avatar_url', 'bio')


@router.patch(
    '/me/profile',
    response_model=ProfileUpdateOut,
    responses={
        401: ERROR_RESPONSES[401],
        422: ERROR_RESPONSES[422],
        404: ERROR_RESPONSES[404],
    },
)
async def update_profile(
    payload: ProfilePatch,
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise ApiError(
            422,
            'VALIDATION_ERROR',
            'Provide at least one field to update.',
            [{'field': 'body', 'message': 'No fields to update.'}],
        )

    city_id = changes.get('home_city_id')
    if city_id is not None:
        city_exists = await conn.fetchval(
            'SELECT EXISTS (SELECT 1 FROM cities WHERE id = $1 AND is_active);', city_id
        )
        if not city_exists:
            raise ApiError(
                422,
                'VALIDATION_ERROR',
                'Request body is invalid.',
                [
                    {
                        'field': 'home_city_id',
                        'message': f'City {city_id} does not exist.',
                    }
                ],
            )

    UPDATE_PROFILE_QUERY = """
        WITH upd AS (
            INSERT INTO user_profiles (user_id, home_city_id, avatar_url, bio)
            VALUES ($1, $2, $3, $4)
            ON CONFLICT (user_id) DO UPDATE SET
                home_city_id = CASE WHEN $5 THEN EXCLUDED.home_city_id ELSE user_profiles.home_city_id END,
                avatar_url = CASE WHEN $6 THEN EXCLUDED.avatar_url ELSE user_profiles.avatar_url END,
                bio = CASE WHEN $7 THEN EXCLUDED.bio ELSE user_profiles.bio END,
                updated_at = NOW()
            RETURNING home_city_id, avatar_url, bio, updated_at
        )
        SELECT upd.*, c.name AS city_name
        FROM upd
        LEFT JOIN cities c ON c.id = upd.home_city_id;
    """

    row = await conn.fetchrow(
        UPDATE_PROFILE_QUERY,
        user['id'],
        changes.get('home_city_id'),
        changes.get('avatar_url'),
        changes.get('bio'),
        'home_city_id' in changes,
        'avatar_url' in changes,
        'bio' in changes,
    )

    if row is None:
        raise ApiError(404, 'NOT_FOUND', 'User not found.')
    return {
        'home_city': {'id': row['home_city_id'], 'name': row['city_name']}
        if row['home_city_id']
        else None,
        'avatar_url': row['avatar_url'],
        'bio': row['bio'],
        'updated_at': row['updated_at'],
    }


class _CityOut(BaseModel):
    id: int
    name: str


class _VenueItem(BaseModel):
    id: int
    name: str
    address: str
    city: _CityOut
    kebab_index: int
    review_count: int


class MyVenuesOut(BaseModel):
    items: list[_VenueItem]


@router.get(
    '/me/venues',
    response_model=MyVenuesOut,
    responses={
        404: ERROR_RESPONSES[404],
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
    },
)
async def get_my_venues(
    user: TokenUser = Depends(get_current_user),
    conn: asyncpg.Connection = Depends(get_conn),
):
    query = dedent("""
        SELECT json_build_object(
            'items', COALESCE(json_agg(
                json_build_object(
                    'id', v.id,
                    'name', v.name,
                    'address', v.address,
                    'city', json_build_object(
                        'id', c.id, 'name', c.name
                    ),
                    'kebab_index', COALESCE(vs.kebab_index, 0),
                    'review_count', vs.review_count,
                    'owner_since', vo.created_at
                ) ORDER BY v.name, v.id
            ), '[]'::json)
        )
        FROM venues v
        JOIN venue_owners vo ON vo.venue_id = v.id
        JOIN cities c ON c.id = v.city_id
        JOIN v_venue_scores vs ON vs.venue_id = v.id
        WHERE vo.user_id = $1;
    """)

    data = await conn.fetchval(query, user['id'])
    if not data:
        raise ApiError(404, 'NOT_FOUND', f'Venues for user {user["id"]} not found.')
    return json.loads(data)
