from __future__ import annotations
from typing import TYPE_CHECKING

from routers.auth import router as auth_router
from routers.users import router as user_router
from routers.admin import router as admin_router
from routers.venues import router as venue_router
from routers.rankings import router as rankings_router
from routers.reviews import router as reviews_router
from routers.geocode import router as geocode_router

if TYPE_CHECKING:
    from fastapi import APIRouter

routers: list[APIRouter] = [
    auth_router,
    user_router,
    venue_router,
    rankings_router,
    reviews_router,
    geocode_router,
    admin_router,
]

__all__ = ('routers',)
