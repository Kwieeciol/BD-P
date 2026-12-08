from __future__ import annotations
from typing import Annotated, Any

import os
import json
import asyncpg
from pathlib import Path
from routers import routers
from textwrap import dedent
from pydantic import BaseModel
from dotenv import load_dotenv
from contextlib import asynccontextmanager
from fastapi import FastAPI, Query, Depends
from utils import get_conn, PaginationResponse
from fastapi.openapi.utils import get_openapi
from scalar_fastapi import get_scalar_api_reference, OpenAPISource
from errors import register_error_handlers, ERROR_RESPONSES

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await asyncpg.create_pool(
        os.environ['DATABASE_URL'], min_size=1, max_size=10
    )
    yield
    await app.state.pool.close()


def load_docs(name: str) -> dict[str, Any]:
    with open(Path(__file__).parent / name, encoding='utf-8') as f:
        return json.load(f)


DOCS = {'pl': load_docs('docs.pl.json'), 'en': load_docs('docs.json')}
DOCS_SOURCES = [
    OpenAPISource(title='Polski', slug='pl', url='/openapi.json', default=True),
    OpenAPISource(title='English', slug='en', url='/openapi.en.json'),
]
api_info = {k: v for k, v in DOCS['pl'].items() if k != 'endpoints'}

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, **api_info)  # type: ignore[arg-type]
for router in routers:
    app.include_router(router)
register_error_handlers(app)

_schemas: dict[str, dict[str, Any]] = {}


def openapi_schema(lang: str = 'pl') -> dict[str, Any]:
    if lang in _schemas:
        return _schemas[lang]

    docs = DOCS[lang]
    schema = get_openapi(
        title=docs['title'],
        version=docs['version'],
        summary=docs['summary'],
        description=docs['description'],
        tags=docs['openapi_tags'],
        routes=app.routes,
    )
    for key, endpoint_docs in docs['endpoints'].items():
        method, path = key.split(' ', 1)
        operation = schema['paths'].get(path, {}).get(method.lower())
        if operation is not None:
            operation.update(endpoint_docs)
    _schemas[lang] = schema
    return schema


app.openapi = openapi_schema  # type: ignore[method-assign]


@app.get('/openapi.en.json', include_in_schema=False)
async def openapi_en():
    return openapi_schema('en')


class _City(BaseModel):
    id: int
    name: str
    voivodeship: str
    count: int


class CitiesOut(PaginationResponse):
    items: list[_City]


@app.get('/cities', responses={422: ERROR_RESPONSES[422]}, response_model=CitiesOut)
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
        'page', $4::int,
        'page_size', $2::int,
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

    data = await conn.fetchval(query, q, page_size, offset, page)
    return json.loads(data)


@app.get('/docs', include_in_schema=False)
async def scalar_html():
    return get_scalar_api_reference(
        sources=DOCS_SOURCES, title=app.title, hide_models=True
    )
