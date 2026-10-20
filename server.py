import os
import asyncpg
from fastapi import FastAPI
from dotenv import load_dotenv
from routers import routers
from contextlib import asynccontextmanager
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
