from __future__ import annotations
from typing import Literal, Annotated

import json
import asyncpg

from decimal import Decimal
from textwrap import dedent
from datetime import datetime
from errors import ERROR_RESPONSES, ApiError
from security import require_admin, TokenUser
from utils import PaginationResponse, get_conn
from fastapi import APIRouter, Depends, Path, Query
from pydantic import BaseModel, EmailStr, field_validator, model_validator, Field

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
    resolved_by: _Author | None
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
                    'id', f.id,
                    'status', f.status,
                    'reason', f.reason,
                    'created_at', f.created_at,
                    'reporter', json_build_object('id', rep.id, 'display_name', rep.display_name),
                    'review', json_build_object(
                        'id', r.id,
                        'status', r.status,
                        'comment', r.comment,
                        'author', json_build_object('id', au.id, 'display_name', au.display_name),
                        'venue', json_build_object('id', v.id, 'name', v.name)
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
                JOIN users rep ON rep.id = f.reporter_id
                JOIN reviews r ON r.id = f.review_id
                JOIN users au ON au.id = r.user_id
                JOIN venues v ON v.id = r.venue_id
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


class AdminUserOut(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    role: str
    is_active: bool
    review_count: int
    owned_venue_ids: list[int]
    created_at: datetime


class AdminUserListOut(BaseModel):
    items: list[AdminUserOut]
    page: int
    page_size: int
    total: int


@router.get(
    '/users',
    response_model=AdminUserListOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        422: ERROR_RESPONSES[422],
    },
)
async def list_users(
    q: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=100,
            description='Search through email or display name',
        ),
    ] = None,
    role: Literal['user', 'owner', 'admin'] | None = None,
    is_active: bool | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(require_admin),
):
    query = dedent("""
        WITH filtered AS (
            SELECT u.id, u.email, u.display_name, ro.name AS role, u.is_active, u.created_at,
                ROW_NUMBER() OVER (ORDER BY u.created_at, u.id) AS pos
            FROM users u
            JOIN roles ro ON ro.id = u.role_id
            WHERE ($1::text IS NULL
                OR u.email ILIKE '%' || $1::text || '%'
                OR u.display_name ILIKE '%' || $1::text || '%')
            AND ($2::text IS NULL OR ro.name = $2::text)
            AND ($3::bool IS NULL OR u.is_active = $3::bool)
        )
        SELECT json_build_object(
            'items', COALESCE((
                SELECT json_agg(json_build_object(
                    'id', f.id,
                    'email', f.email,
                    'display_name', f.display_name,
                    'role', f.role,
                    'is_active', f.is_active,
                    'review_count', (SELECT count(*) FROM reviews r
                                    WHERE r.user_id = f.id AND r.is_active),
                    'owned_venue_ids', COALESCE((SELECT json_agg(vo.venue_id ORDER BY vo.venue_id)
                                                FROM venue_owners vo
                                                WHERE vo.user_id = f.id AND vo.is_active), '[]'::json),
                    'created_at', f.created_at
                ) ORDER BY f.pos)
                FROM filtered f
                WHERE f.pos > ($4::int - 1) * $5::int AND f.pos <= $4::int * $5::int
            ), '[]'::json),
            'page', $4::int,
            'page_size', $5::int,
            'total', (SELECT count(*) FROM filtered)
        );
    """)
    data = await conn.fetchval(query, q, role, is_active, page, page_size)
    return json.loads(data or '{}')


class AdminUserPatch(BaseModel):
    model_config = {'extra': 'forbid'}

    role: Literal['user', 'owner', 'admin'] | None = None
    is_active: bool | None = None

    @field_validator('role', 'is_active')
    @classmethod
    def not_null(cls, v):
        if v is None:
            raise ValueError('Field cannot be null.')
        return v

    @model_validator(mode='after')
    def at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError('Provide at least one field to update.')
        return self


class AdminUserUpdatedOut(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    role: str
    is_active: bool
    updated_at: datetime


@router.patch(
    '/users/{user_id}',
    response_model=AdminUserUpdatedOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        422: ERROR_RESPONSES[422],
    },
)
async def update_user(
    payload: AdminUserPatch,
    user_id: Annotated[int, Path(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    admin: TokenUser = Depends(require_admin),
):
    result = await conn.fetchrow(
        'SELECT * FROM admin_update_user($1::int, $2::int, $3::text, $4::boolean);',
        user_id,
        admin['id'],
        payload.role,
        payload.is_active,
    )

    if result is None or result['status'] == 'self':
        raise ApiError(
            422,
            'VALIDATION_ERROR',
            'You cannot change your own role or deactivate yourself.',
            [{'field': 'user_id', 'message': 'Not allowed for your own account.'}],
        )
    if result['status'] == 'unknown_role':
        raise ApiError(
            422,
            'VALIDATION_ERROR',
            'Request body is invalid.',
            [{'field': 'role', 'message': f'Role {payload.role} does not exist.'}],
        )
    if result['status'] == 'not_found':
        raise ApiError(404, 'NOT_FOUND', f'User {user_id} not found.')
    return json.loads(result['data'])


class AdminVenueCreate(BaseModel):
    model_config = {'extra': 'forbid'}

    city_id: int = Field(ge=1, examples=[1])
    name: str = Field(min_length=2, max_length=150, examples=['Kebab E'])
    address: str = Field(min_length=3, max_length=255, examples=['Kuźnicza 10'])
    latitude: Decimal = Field(
        ge=-90, le=90, max_digits=9, decimal_places=6, examples=[51.1124]
    )
    longitude: Decimal = Field(
        ge=-180, le=180, max_digits=9, decimal_places=6, examples=[17.0341]
    )

    @field_validator('name', 'address', mode='before')
    @classmethod
    def strip_text(cls, v):
        return v.strip() if isinstance(v, str) else v


_City = _Venue


class AdminVenueOut(BaseModel):
    id: int
    city: _City
    name: str
    address: str
    latitude: float
    longitude: float
    kebab_index: int
    review_count: int
    has_enough_reviews: bool
    created_at: datetime


@router.post(
    '/venues',
    status_code=201,
    response_model=AdminVenueOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        422: ERROR_RESPONSES[422],
    },
)
async def add_venue(
    payload: AdminVenueCreate,
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(require_admin),
):
    result = await conn.fetchrow(
        'SELECT * FROM admin_add_venue($1::int, $2::text, $3::text, $4::numeric, $5::numeric);',
        payload.city_id,
        payload.name,
        payload.address,
        payload.latitude,
        payload.longitude,
    )

    if result is None or result['status'] == 'city_not_found':
        raise ApiError(
            422,
            'VALIDATION_ERROR',
            'Request body is invalid.',
            [
                {
                    'field': 'city_id',
                    'message': f'City {payload.city_id} does not exist.',
                }
            ],
        )
    return json.loads(result['data'])


class AdminVenueListItem(BaseModel):
    id: int
    name: str
    address: str
    city: _City
    is_active: bool


class AdminVenueListOut(PaginationResponse):
    items: list[AdminVenueListItem]


@router.get(
    '/venues',
    response_model=AdminVenueListOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        422: ERROR_RESPONSES[422],
    },
)
async def list_venues(
    q: Annotated[
        str | None,
        Query(
            min_length=1, max_length=100, description='Search through name or address'
        ),
    ] = None,
    is_active: bool | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(require_admin),
):
    query = dedent("""
        WITH filtered AS (
            SELECT v.id, v.name, v.address, v.is_active, c.id AS city_id, c.name AS city_name,
                ROW_NUMBER() OVER (ORDER BY v.name, v.id) AS pos
            FROM venues v
            JOIN cities c ON c.id = v.city_id
            WHERE ($1::text IS NULL
                OR v.name ILIKE '%' || $1::text || '%'
                OR v.address ILIKE '%' || $1::text || '%')
            AND ($2::bool IS NULL OR v.is_active = $2::bool)
        )
        SELECT json_build_object(
            'items', COALESCE((
                SELECT json_agg(json_build_object(
                    'id', f.id,
                    'name', f.name,
                    'address', f.address,
                    'city', json_build_object('id', f.city_id, 'name', f.city_name),
                    'is_active', f.is_active
                ) ORDER BY f.pos)
                FROM filtered f
                WHERE f.pos > ($3::int - 1) * $4::int AND f.pos <= $3::int * $4::int
            ), '[]'::json),
            'page', $3::int,
            'page_size', $4::int,
            'total', (SELECT count(*) FROM filtered)
        );
    """)
    data = await conn.fetchval(query, q, is_active, page, page_size)
    return json.loads(data)


class AdminVenuePatch(BaseModel):
    model_config = {'extra': 'forbid'}

    is_active: bool


class AdminVenueStatusOut(BaseModel):
    id: int
    name: str
    city: _City
    is_active: bool
    updated_at: datetime


@router.patch(
    '/venues/{venue_id}',
    response_model=AdminVenueStatusOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        422: ERROR_RESPONSES[422],
    },
)
async def set_venue_active(
    payload: AdminVenuePatch,
    venue_id: Annotated[int, Path(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(require_admin),
):
    data = await conn.fetchval(
        'SELECT admin_set_venue_active($1::int, $2::boolean);',
        venue_id,
        payload.is_active,
    )
    if data is None:
        raise ApiError(404, 'NOT_FOUND', f'Venue {venue_id} not found.')
    return json.loads(data)


class VenueOwnerCreate(BaseModel):
    model_config = {'extra': 'forbid'}

    user_id: int = Field(ge=1, examples=[8])
    venue_id: int = Field(ge=1, examples=[1])


class OwnerUserOut(BaseModel):
    id: int
    display_name: str
    role: str


class VenueOwnerOut(BaseModel):
    id: int
    user: OwnerUserOut
    venue: _Venue
    role_changed: bool
    created_at: datetime


@router.post(
    '/venue-owners',
    status_code=201,
    response_model=VenueOwnerOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        409: ERROR_RESPONSES[409],
        422: ERROR_RESPONSES[422],
    },
)
async def add_venue_owner(
    payload: VenueOwnerCreate,
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(require_admin),
):
    result = await conn.fetchrow(
        'SELECT * FROM admin_add_venue_owner($1::int, $2::int);',
        payload.user_id,
        payload.venue_id,
    )

    if result is None or result['status'] == 'user_not_found':
        raise ApiError(
            422,
            'VALIDATION_ERROR',
            'Request body is invalid.',
            [
                {
                    'field': 'user_id',
                    'message': f'User {payload.user_id} does not exist or is inactive.',
                }
            ],
        )
    if result['status'] == 'venue_not_found':
        raise ApiError(
            422,
            'VALIDATION_ERROR',
            'Request body is invalid.',
            [
                {
                    'field': 'venue_id',
                    'message': f'Venue {payload.venue_id} does not exist.',
                }
            ],
        )
    if result['status'] == 'owner_exists':
        raise ApiError(
            409,
            'OWNER_EXISTS',
            f'User {payload.user_id} is already an owner of venue {payload.venue_id}.',
        )
    return json.loads(result['data'])


@router.delete(
    '/venue-owners/{link_id}',
    status_code=204,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        422: ERROR_RESPONSES[422],
    },
)
async def remove_venue_owner(
    link_id: Annotated[
        int,
        Path(ge=1, description='Assignment id returned by POST /admin/venue-owners.'),
    ],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(require_admin),
):
    status = await conn.fetchval('SELECT admin_remove_venue_owner($1::int);', link_id)
    if status == 'not_found':
        raise ApiError(404, 'NOT_FOUND', f'Owner assignment {link_id} not found.')
