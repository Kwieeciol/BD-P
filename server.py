from fastapi import FastAPI
from routers import auth_router
from errors import register_error_handlers, ERROR_RESPONSES

app = FastAPI(responses=ERROR_RESPONSES)  # type: ignore[arg-type]
app.include_router(auth_router)
register_error_handlers(app)
