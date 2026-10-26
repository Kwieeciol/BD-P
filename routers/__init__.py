from routers.auth import router as auth_router
from routers.users import router as user_router
from routers.venues import router as venue_router
from routers.rankings import router as rankings_router
from routers.reviews import router as reviews_router
from fastapi import APIRouter

routers: list[APIRouter] = [
    auth_router,
    user_router,
    venue_router,
    rankings_router,
    reviews_router,
]

__all__ = ('routers',)
