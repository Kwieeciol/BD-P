import os
import asyncpg
from fastapi import FastAPI
from dotenv import load_dotenv
from routers import auth_router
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
app.include_router(auth_router)
register_error_handlers(app)
