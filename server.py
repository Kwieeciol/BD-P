from __future__ import annotations
from typing import Annotated

import os
import json
import asyncpg
from utils import get_conn
from routers import routers
from textwrap import dedent
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from fastapi import FastAPI, Query, Depends
from errors import register_error_handlers, ERROR_RESPONSES

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await asyncpg.create_pool(
        os.environ['DATABASE_URL'], min_size=1, max_size=10
    )
    yield
    await app.state.pool.close()


app = FastAPI(responses=ERROR_RESPONSES, lifespan=lifespan)  # type: ignore[arg-type]
for router in routers:
    app.include_router(router)
register_error_handlers(app)


@app.get('/cities')
async def get_cities(
    q: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    page: int = 1,
    page_size: int = 20,
    conn: asyncpg.Connection = Depends(get_conn),
):
    offset = (page - 1) * page_size
    query = dedent("""
    SELECT json_build_object(
        'items', COALESCE(
            json_agg(json_build_object('id', t.id, 'name', t.name, 'voivodeship', t.voivodeship, 'count', t.count)
            ORDER BY t.name, t.id), '[]'::json
        ),
        'page', 1,
        'page_size', 10,
        'total', (
            SELECT COUNT(*) FROM cities c WHERE c.is_active AND ($1::text IS NULL OR c.name ILIKE '%' || $1 || '%')
        )
    )
    FROM (
        SELECT c.id, c.name, c.voivodeship, COUNT(v.id) AS count
        FROM cities c LEFT JOIN venues v ON v.city_id = c.id
        WHERE c.is_active AND ($1::text IS NULL OR c.name ILIKE '%' || $1 || '%')
        GROUP BY c.id ORDER BY c.name, c.id LIMIT $2 OFFSET $3
    ) t;
    """)

    data = await conn.fetchval(query, q, page_size, offset)
    return json.loads(data)
