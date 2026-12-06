from __future__ import annotations
from typing import Annotated, Literal

import json
import asyncpg
from decimal import Decimal
from textwrap import dedent
from zoneinfo import ZoneInfo
from datetime import datetime, time
from errors import ERROR_RESPONSES, ApiError
from utils import get_conn, PaginationResponse
from fastapi import APIRouter, Query, Depends, Path
from security import get_optional_user, TokenUser, get_current_user
from pydantic import BaseModel, Field, field_validator, model_validator
from routers.admin import AdminVenueCreate, AdminVenueOut

router = APIRouter(prefix='/venues', tags=['venues'])
WARSAW_TIMEZONE = ZoneInfo('Europe/Warsaw')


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
                    'id', t.id,
                    'name', t.name,
                    'address', t.address,
                    'city', json_build_object(
                        'id', t.city_id, 'name', t.city_name
                    ),
                    'kebab_index', COALESCE(t.kebab_index, 0),
                    'review_count', COALESCE(t.review_count, 0),
                    'has_enough_reviews', COALESCE(t.review_count, 0) >= 5
                ) ORDER BY t.name, t.id), '[]'::json),
                'page', $3::int,
                'page_size', $4::int,
                'total', (
                    SELECT COUNT(*) FROM venues v
                    WHERE v.city_id = $1 AND v.is_active
                    AND ($2::text IS NULL OR v.name ILIKE '%' || $2 || '%')
                )
            )
        FROM (
            SELECT v.id, v.name, v.address, c.id AS city_id, c.name AS city_name,
                vs.kebab_index, vs.review_count
            FROM v_venue_scores vs
            JOIN venues v ON vs.venue_id = v.id
            JOIN cities c ON vs.city_id = c.id
            WHERE vs.city_id = $1
                AND v.is_active
                AND ($2::text IS NULL OR v.name ILIKE '%' || $2 || '%')
            ORDER BY v.name, v.id
            LIMIT $4 OFFSET $5
        ) t;
    """)

    data = await conn.fetchval(query, city_id, q, page, page_size, offset)
    return json.loads(data)


class _OpenNowVenue(BaseModel):
    id: int
    name: str
    address: str
    latitude: float
    longitude: float
    distance_m: float
    kebab_index: int
    has_enough_reviews: bool
    open_until: str
    closes_after_midnight: bool


class _Origin(BaseModel):
    lat: float
    lng: float


class OpenNowVenueOut(PaginationResponse):
    at: datetime
    origin: _Origin
    radius_km: float
    items: list[_OpenNowVenue]


@router.get(
    '/open-now', response_model=OpenNowVenueOut, responses={422: ERROR_RESPONSES[422]}
)
async def open_now(
    lat: Annotated[float, Query(ge=-90, le=90)],
    lng: Annotated[float, Query(ge=-180, le=180)],
    radius_km: Annotated[float, Query(gt=0, le=50)] = 2,
    sort: Literal['distance', 'name', 'rating'] = 'distance',
    page: int = 1,
    page_size: int = 20,
    at: datetime | None = None,
    conn: asyncpg.Connection = Depends(get_conn),
):
    if at is None:
        at = datetime.now(WARSAW_TIMEZONE)
    elif at.tzinfo is None:
        at = at.replace(tzinfo=WARSAW_TIMEZONE)
    query = dedent("""
        WITH candidates AS (
            SELECT v.id, v.name, v.address, v.latitude, v.longitude,
                distance_m($1::float8, $2::float8, v.latitude, v.longitude) AS distance_m,
                CASE WHEN s.review_count >= 5 THEN s.kebab_index END AS kebab_index,
                s.review_count >= 5 AS has_enough_reviews,
                o.close_time, o.closes_after_midnight
            FROM venues_open_at($5::timestamptz) o
            JOIN venues v ON v.id = o.venue_id
            JOIN v_venue_scores s ON s.venue_id = v.id
            WHERE v.is_active
            AND distance_m($1::float8, $2::float8, v.latitude, v.longitude) <= $3::float8 * 1000
        ),
        page AS (
            SELECT * FROM candidates
            ORDER BY CASE WHEN $4::text = 'rating' THEN kebab_index END DESC NULLS LAST,
                    CASE WHEN $4::text = 'name' THEN name END,
                    distance_m, id
            LIMIT $7::int OFFSET ($6::int - 1) * $7::int
        )
        SELECT json_build_object(
            'at', $5::timestamptz,
            'origin', json_build_object('lat', $1::float8, 'lng', $2::float8),
            'radius_km', $3::float8,
            'items', COALESCE((
                SELECT json_agg(json_build_object(
                    'id', p.id, 'name', p.name, 'address', p.address,
                    'latitude', p.latitude, 'longitude', p.longitude,
                    'distance_m', p.distance_m,
                    'kebab_index', COALESCE(p.kebab_index, 0),
                    'has_enough_reviews', p.has_enough_reviews,
                    'open_until', to_char(p.close_time, 'HH24:MI'),
                    'closes_after_midnight', p.closes_after_midnight
                ) ORDER BY CASE WHEN $4::text = 'rating' THEN p.kebab_index END DESC NULLS LAST,
                        CASE WHEN $4::text = 'name' THEN p.name END,
                        p.distance_m, p.id)
                FROM page p), '[]'::json),
            'page', $6::int,
            'page_size', $7::int,
            'total', (SELECT count(*) FROM candidates)
        );
    """)

    data = await conn.fetchval(query, lat, lng, radius_km, sort, at, page, page_size)
    return json.loads(data)


class CityOut(BaseModel):
    id: int
    name: str


class CategoryAveragesOut(BaseModel):
    sauce: float | None = None
    meat: float | None = None
    portion: float | None = None
    cleanliness: float | None = None
    survival: float | None = None


class OpeningHoursOut(BaseModel):
    day_of_week: int = Field(ge=0, le=6, description='0 = niedziela, 6 = sobota')
    open_time: str = Field(examples=['11:00'])
    close_time: str = Field(examples=['04:00'])


class MenuItemOut(BaseModel):
    id: int
    name: str
    price: str = Field(examples=['24.00'])


class VenueDetailsOut(BaseModel):
    id: int
    name: str
    address: str
    city: CityOut
    latitude: float
    longitude: float
    kebab_index: int | None = None
    review_count: int
    has_enough_reviews: bool
    category_averages: CategoryAveragesOut
    is_open_now: bool
    opening_hours: list[OpeningHoursOut]
    menu: list[MenuItemOut]
    can_edit: bool


@router.get(
    '/{venue_id}', response_model=VenueDetailsOut, responses={404: ERROR_RESPONSES[404]}
)
async def get_venue(
    venue_id: Annotated[int, Path(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser | None = Depends(get_optional_user),
):
    query = dedent("""
        SELECT json_build_object(
            'id', v.id,
            'name', v.name,
            'address', v.address,
            'city', json_build_object('id', c.id, 'name', c.name),
            'latitude', v.latitude,
            'longitude', v.longitude,
            'kebab_index', CASE WHEN s.review_count >= 5 THEN s.kebab_index END,
            'review_count', s.review_count,
            'has_enough_reviews', s.review_count >= 5,
            'category_averages', (
                SELECT json_build_object(
                    'sauce', ROUND(AVG(rs.score) FILTER (WHERE rc.name = 'sos'), 1),
                    'meat', ROUND(AVG(rs.score) FILTER (WHERE rc.name = 'mięso'), 1),
                    'portion', ROUND(AVG(rs.score) FILTER (WHERE rc.name = 'porcja'), 1),
                    'cleanliness', ROUND(AVG(rs.score) FILTER (WHERE rc.name = 'czystość'), 1),
                    'survival', ROUND(AVG(rs.score) FILTER (WHERE rc.name = 'przeżywalność'), 1)
                )
                FROM reviews r
                JOIN review_scores rs ON rs.review_id = r.id
                JOIN rating_categories rc ON rc.id = rs.category_id
                WHERE r.venue_id = v.id AND r.status = 'visible' AND r.is_active
            ),
            'is_open_now', EXISTS (SELECT 1 FROM venues_open_at($2::timestamptz) o WHERE o.venue_id = v.id),
            'opening_hours', COALESCE((
                SELECT json_agg(json_build_object(
                    'day_of_week', oh.day_of_week,
                    'open_time', to_char(oh.open_time, 'HH24:MI'),
                    'close_time', to_char(oh.close_time, 'HH24:MI')
                ) ORDER BY oh.day_of_week)
                FROM opening_hours oh
                WHERE oh.venue_id = v.id AND oh.is_active
            ), '[]'::json),
            'menu', COALESCE((
                SELECT json_agg(json_build_object(
                    'id', m.id, 'name', m.name, 'price', m.price::text
                ) ORDER BY m.id)
                FROM menu_items m
                WHERE m.venue_id = v.id AND m.is_active
            ), '[]'::json),
            'can_edit', $3::int IS NOT NULL AND (
                EXISTS (SELECT 1 FROM users u JOIN roles ro ON ro.id = u.role_id
                        WHERE u.id = $3::int AND ro.name = 'admin')
                OR EXISTS (SELECT 1 FROM venue_owners vo
                        WHERE vo.user_id = $3::int AND vo.venue_id = v.id AND vo.is_active)
            )
        )
        FROM venues v
        JOIN cities c ON c.id = v.city_id
        JOIN v_venue_scores s ON s.venue_id = v.id
        WHERE v.id = $1::int AND v.is_active;
    """)
    data = await conn.fetchval(
        query, venue_id, datetime.now(WARSAW_TIMEZONE), user['id'] if user else None
    )
    if data is None:
        raise ApiError(404, 'NOT_FOUND', f'Venue {venue_id} not found.')
    return json.loads(data)


class _ReviewAuthorOut(BaseModel):
    id: int
    display_name: str


class _ReviewScoresOut(BaseModel):
    sauce: int
    meat: int
    portion: int
    cleanliness: int
    survival: int


class _ReviewOut(BaseModel):
    id: int
    author: _ReviewAuthorOut
    comment: str | None = None
    scores: _ReviewScoresOut
    average: float
    created_at: datetime


class ReviewListOut(PaginationResponse):
    items: list[_ReviewOut]


@router.get(
    '/{venue_id}/reviews',
    response_model=ReviewListOut,
    responses={404: ERROR_RESPONSES[404], 422: ERROR_RESPONSES[422]},
)
async def get_venue_reviews(
    venue_id: Annotated[int, Path(ge=1)],
    page: int = 1,
    page_size: int = 20,
    sort: Literal['newest', 'highest', 'lowest'] = 'newest',
    conn: asyncpg.Connection = Depends(get_conn),
):
    query = dedent("""
        WITH venue_reviews AS (
            SELECT r.id, r.comment, r.created_at,
                u.id AS author_id, u.display_name,
                MAX(rs.score) FILTER (WHERE rc.name = 'sos') AS sauce,
                MAX(rs.score) FILTER (WHERE rc.name = 'mięso') AS meat,
                MAX(rs.score) FILTER (WHERE rc.name = 'porcja') AS portion,
                MAX(rs.score) FILTER (WHERE rc.name = 'czystość') AS cleanliness,
                MAX(rs.score) FILTER (WHERE rc.name = 'przeżywalność') AS survival,
                ROUND(AVG(rs.score), 1) AS average
            FROM reviews r
            JOIN users u ON u.id = r.user_id
            JOIN review_scores rs ON rs.review_id = r.id
            JOIN rating_categories rc ON rc.id = rs.category_id
            WHERE r.venue_id = $1::int AND r.status = 'visible' AND r.is_active
            GROUP BY r.id, u.id
        ),
        ordered AS (
            SELECT *,
                ROW_NUMBER() OVER (
                    ORDER BY CASE WHEN $4::text = 'highest' THEN average END DESC NULLS LAST,
                                CASE WHEN $4::text = 'lowest'  THEN average END ASC  NULLS LAST,
                                created_at DESC, id DESC
                ) AS pos
            FROM venue_reviews
        )
        SELECT json_build_object(
            'items', COALESCE((
                SELECT json_agg(json_build_object(
                    'id', o.id,
                    'author', json_build_object('id', o.author_id, 'display_name', o.display_name),
                    'comment', o.comment,
                    'scores', json_build_object(
                        'sauce', o.sauce, 'meat', o.meat, 'portion', o.portion,
                        'cleanliness', o.cleanliness, 'survival', o.survival
                    ),
                    'average', o.average,
                    'created_at', o.created_at
                ) ORDER BY o.pos)
                FROM ordered o
                WHERE o.pos > ($2::int - 1) * $3::int AND o.pos <= $2::int * $3::int
            ), '[]'::json),
            'page', $2::int,
            'page_size', $3::int,
            'total', (SELECT count(*) FROM ordered)
        )
        FROM venues v
        WHERE v.id = $1::int AND v.is_active;
    """)

    data = await conn.fetchval(query, venue_id, page, page_size, sort)
    if data is None:
        raise ApiError(404, 'NOT_FOUND', f'Venue {venue_id} not found.')
    return json.loads(data)


class ScoresIn(BaseModel):
    model_config = {'extra': 'forbid'}

    sauce: int = Field(ge=1, le=5)
    meat: int = Field(ge=1, le=5)
    portion: int = Field(ge=1, le=5)
    cleanliness: int = Field(ge=1, le=5)
    survival: int = Field(ge=1, le=5)


class ReviewCreate(BaseModel):
    model_config = {'extra': 'forbid'}

    comment: str | None = Field(default=None, max_length=1000)
    scores: ScoresIn

    @field_validator('comment')
    @classmethod
    def empty_to_none(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = v.strip()
        return v or None


class _AuthorOut(BaseModel):
    id: int
    display_name: str


class _ReviewCreateOut(BaseModel):
    id: int
    venue_id: int
    author: _AuthorOut
    comment: str | None
    scores: ScoresIn
    average: float | int
    status: str
    created_at: datetime


class _VenueScoreOut(BaseModel):
    kebab_index: int | None
    review_count: int
    has_enough_reviews: bool
    reviews_missing: int


class _BadgeOut(BaseModel):
    id: int
    name: str
    description: str


class CreateReviewOut(BaseModel):
    review: _ReviewCreateOut
    venue_score: _VenueScoreOut
    new_badges: list[_BadgeOut]


@router.post(
    '/{venue_id}/reviews',
    response_model=CreateReviewOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        409: ERROR_RESPONSES[409],
        422: ERROR_RESPONSES[422],
    },
)
async def create_review(
    payload: ReviewCreate,
    venue_id: int,
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    p_query = 'CALL sp_add_review($1::int, $2::int, $3::text, $4::int[]);'
    scores = [
        payload.scores.sauce,
        payload.scores.meat,
        payload.scores.portion,
        payload.scores.cleanliness,
        payload.scores.survival,
    ]
    s_query = dedent("""
        SELECT json_build_object(
            'review', json_build_object(
                'id', r.id,
                'venue_id', r.venue_id,
                'author', json_build_object('id', u.id, 'display_name', u.display_name),
                'comment', r.comment,
                'scores', sc.scores,
                'average', sc.average,
                'status', r.status,
                'created_at', r.created_at
            ),
            'venue_score', json_build_object(
                'kebab_index', CASE WHEN s.review_count >= 5 THEN s.kebab_index ELSE 0 END,
                'review_count', s.review_count,
                'has_enough_reviews', s.review_count >= 5,
                'reviews_missing', GREATEST(5 - s.review_count, 0)
            ),
            'new_badges', COALESCE((
                SELECT json_agg(json_build_object('id', b.id, 'name', b.name, 'description', b.description)
                                ORDER BY b.required_reviews)
                FROM badges b
                WHERE b.id = ANY($2::int[])
            ), '[]'::json)
        )
        FROM reviews r
        JOIN users u ON u.id = r.user_id
        JOIN v_venue_scores s ON s.venue_id = r.venue_id
        CROSS JOIN LATERAL (
            SELECT json_build_object(
                    'sauce', MAX(rs.score) FILTER (WHERE rc.name = 'sos'),
                    'meat', MAX(rs.score) FILTER (WHERE rc.name = 'mięso'),
                    'portion', MAX(rs.score) FILTER (WHERE rc.name = 'porcja'),
                    'cleanliness', MAX(rs.score) FILTER (WHERE rc.name = 'czystość'),
                    'survival', MAX(rs.score) FILTER (WHERE rc.name = 'przeżywalność')
                ) AS scores,
                ROUND(AVG(rs.score), 1) AS average
            FROM review_scores rs
            JOIN rating_categories rc ON rc.id = rs.category_id
            WHERE rs.review_id = r.id
        ) sc
        WHERE r.id = $1::int;
    """)
    check_query = dedent("""
        SELECT v.is_active,
               EXISTS (
                   SELECT 1 FROM venue_owners vo
                   WHERE vo.venue_id = v.id AND vo.user_id = $2::int AND vo.is_active
               ) AS is_owner
        FROM venues v
        WHERE v.id = $1::int;
    """)

    async with conn.transaction():
        venue = await conn.fetchrow(check_query, venue_id, user['id'])
        if venue is None or not venue['is_active']:
            raise ApiError(404, 'NOT_FOUND', f'Venue {venue_id} not found.')
        if venue['is_owner']:
            raise ApiError(403, 'FORBIDDEN', 'Owners cannot review their own venue.')

        try:
            r = await conn.fetchrow(
                p_query, user['id'], venue_id, payload.comment, scores
            )
        except asyncpg.UniqueViolationError as e:
            raise ApiError(
                409,
                'REVIEW_EXISTS',
                'You have already reviewed this venue.',
                [{'field': 'venue_id', 'message': 'One review per venue.'}],
            ) from e

        if r is None:  # never gonna happen
            raise ApiError(404, 'NOT_FOUND', 'Review not found.')

        data = await conn.fetchval(s_query, r['p_review_id'], r['p_new_badges'])

    if data is None:
        raise ApiError(404, 'NOT_FOUND', 'Review not found.')
    return json.loads(data)


DAY_NAMES = [
    'niedziela',
    'poniedziałek',
    'wtorek',
    'środa',
    'czwartek',
    'piątek',
    'sobota',
]


class OpeningHoursIn(BaseModel):
    model_config = {'extra': 'forbid'}

    day_of_week: int = Field(ge=0, le=6, description='0-niedziela, 6-sobota')
    open_time: time = Field(examples=['11:00'])
    close_time: time = Field(examples=['04:00'])

    @field_validator('open_time', 'close_time')
    @classmethod
    def whole_minutes(cls, v: time) -> time:
        if v.second or v.microsecond or v.tzinfo:
            raise ValueError('Use HH:MM without seconds or timezone')
        return v

    @model_validator(mode='after')
    def open_differs_from_close(self):
        if self.open_time == self.close_time:
            raise ValueError('open_time and close_time must differ')
        return self

    @property
    def past_midnight(self) -> bool:
        return self.close_time < self.open_time


class OpeningHoursPut(BaseModel):
    model_config = {'extra': 'forbid'}

    days: list[OpeningHoursIn] = Field(max_length=7)

    @field_validator('days')
    @classmethod
    def check_week(cls, days: list[OpeningHoursIn]) -> list[OpeningHoursIn]:
        seen: dict[int, int] = {}
        for i, d in enumerate(days):
            if d.day_of_week in seen:
                raise ValueError(
                    f'Day {d.day_of_week} ({DAY_NAMES[d.day_of_week]}) appears twice: '
                    f'days[{seen[d.day_of_week]}] and days[{i}].'
                )
            seen[d.day_of_week] = i

        by_day = {d.day_of_week: d for d in days}
        for d in days:
            nxt = by_day.get((d.day_of_week + 1) % 7)
            if d.past_midnight and nxt and nxt.open_time < d.close_time:
                raise ValueError(
                    f'{DAY_NAMES[d.day_of_week].capitalize()} closes at {d.close_time:%H:%M}, '
                    f'but {DAY_NAMES[nxt.day_of_week]} opens earlier, at {nxt.open_time:%H:%M}.'
                )
        return days


class OpeningHoursPutOut(BaseModel):
    venue_id: int
    opening_hours: list[OpeningHoursOut]
    updated_at: datetime


@router.put(
    '/{venue_id}/opening-hours',
    response_model=OpeningHoursPutOut,
    responses={
        401: ERROR_RESPONSES[401],
        404: ERROR_RESPONSES[404],
        403: ERROR_RESPONSES[403],
        422: ERROR_RESPONSES[422],
    },
)
async def set_opening_hours(
    payload: OpeningHoursPut,
    venue_id: Annotated[int, Path(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    result = await conn.fetchrow(
        'SELECT * FROM set_opening_hours($1::int, $2::int, $3::smallint[], $4::time[], $5::time[]);',
        venue_id,
        user['id'],
        [d.day_of_week for d in payload.days],
        [d.open_time for d in payload.days],
        [d.close_time for d in payload.days],
    )

    if result is None or result['status'] == 'not_found':
        raise ApiError(404, 'NOT_FOUND', f'Venue {venue_id} not found.')
    if result['status'] == 'forbidden':
        raise ApiError(403, 'FORBIDDEN', f'You are not an owner of venue {venue_id}.')
    return json.loads(result['data'])


class MenuItemCreate(BaseModel):
    model_config = {'extra': 'forbid'}

    name: str = Field(min_length=2, max_length=150, examples=['Kebab talerz XXL'])
    price: Decimal = Field(gt=0, max_digits=6, decimal_places=2, examples=['38.50'])

    @field_validator('name', mode='before')
    @classmethod
    def strip_name(cls, v):
        return v.strip() if isinstance(v, str) else v


class MenuCreateItemOut(BaseModel):
    id: int
    venue_id: int
    name: str
    price: str = Field(examples=['38.50'])
    created_at: datetime
    updated_at: datetime


@router.post(
    '/{venue_id}/menu-items',
    status_code=201,
    response_model=MenuCreateItemOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        422: ERROR_RESPONSES[422],
    },
)
async def add_menu_items(
    payload: MenuItemCreate,
    venue_id: Annotated[int, Path(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    result = await conn.fetchrow(
        'SELECT * FROM add_menu_item($1::int, $2::int, $3::text, $4::numeric);',
        venue_id,
        user['id'],
        payload.name,
        payload.price,
    )

    if result is None or result['status'] == 'not_found':
        raise ApiError(404, 'NOT_FOUND', f'Venue {venue_id} not found.')
    if result['status'] == 'forbidden':
        raise ApiError(403, 'FORBIDDEN', f'You are not an owner of venue {venue_id}.')
    return json.loads(result['data'])


class MenuItemPatch(BaseModel):
    model_config = {'extra': 'forbid'}

    name: str | None = Field(
        default=None, min_length=2, max_length=150, examples=['Kebab w bułce']
    )
    price: Decimal | None = Field(
        default=None, gt=0, max_digits=6, decimal_places=2, examples=['26.00']
    )

    @field_validator('name', mode='before')
    @classmethod
    def strip_name(cls, v):
        return v.strip() if isinstance(v, str) else v

    @field_validator('name', 'price')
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


class MenuItemFullOut(BaseModel):
    id: int
    venue_id: int
    name: str
    price: str = Field(examples=['38.50'])
    created_at: datetime
    updated_at: datetime


@router.patch(
    '/{venue_id}/menu-items/{item_id}',
    response_model=MenuItemFullOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        422: ERROR_RESPONSES[422],
    },
)
async def update_menu_item(
    payload: MenuItemPatch,
    venue_id: Annotated[int, Path(ge=1)],
    item_id: Annotated[int, Path(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    result = await conn.fetchrow(
        'SELECT * FROM update_menu_item($1::int, $2::int, $3::int, $4::text, $5::numeric);',
        venue_id,
        user['id'],
        item_id,
        payload.name,
        payload.price,
    )

    if result is None or result['status'] == 'not_found':
        raise ApiError(404, 'NOT_FOUND', f'Venue {venue_id} not found.')
    if result is None or result['status'] == 'forbidden':
        raise ApiError(403, 'FORBIDDEN', f'You are not an owner of venue {venue_id}.')
    if result['status'] == 'item_not_found':
        raise ApiError(
            404, 'NOT_FOUND', f'Menu item {item_id} not found in venue {venue_id}.'
        )
    return json.loads(result['data'])


@router.delete(
    '/{venue_id}/menu-items/{item_id}',
    status_code=204,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        404: ERROR_RESPONSES[404],
        422: ERROR_RESPONSES[422],
    },
)
async def delete_menu_item(
    venue_id: Annotated[int, Path(ge=1)],
    item_id: Annotated[int, Path(ge=1)],
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    status = await conn.fetchval(
        'SELECT delete_menu_item($1::int, $2::int, $3::int);',
        venue_id,
        user['id'],
        item_id,
    )

    if status == 'not_found':
        raise ApiError(404, 'NOT_FOUND', f'Venue {venue_id} not found.')
    if status == 'forbidden':
        raise ApiError(403, 'FORBIDDEN', f'You are not an owner of venue {venue_id}.')
    if status == 'item_not_found':
        raise ApiError(
            404, 'NOT_FOUND', f'Menu item {item_id} not found in venue {venue_id}.'
        )


@router.post(
    '',
    status_code=201,
    response_model=AdminVenueOut,
    responses={
        401: ERROR_RESPONSES[401],
        403: ERROR_RESPONSES[403],
        422: ERROR_RESPONSES[422],
    },
)
async def create_own_venue(
    payload: AdminVenueCreate,
    conn: asyncpg.Connection = Depends(get_conn),
    user: TokenUser = Depends(get_current_user),
):
    """Any logged-in user can add their own venue and becomes its owner
    (a plain user is promoted to the owner role)."""
    async with conn.transaction():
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
        venue = json.loads(result['data'])
        await conn.fetchrow(
            'SELECT * FROM admin_add_venue_owner($1::int, $2::int);',
            user['id'],
            venue['id'],
        )
    return venue
