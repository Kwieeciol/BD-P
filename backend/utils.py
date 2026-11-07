from __future__ import annotations
import asyncpg
from fastapi import Request
from pydantic import BaseModel
from typing import AsyncGenerator


async def get_conn(r: Request) -> AsyncGenerator[asyncpg.Connection]:
    async with r.app.state.pool.acquire() as conn:
        yield conn


class PaginationResponse(BaseModel):
    page: int
    page_size: int
    total: int
