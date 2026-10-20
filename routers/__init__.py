from routers.auth import router as auth_router
from routers.users import router as user_router
from fastapi import APIRouter

routers: list[APIRouter] = [auth_router, user_router]

__all__ = ('routers',)
