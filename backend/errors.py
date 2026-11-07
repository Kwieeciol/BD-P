from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from psycopg import errors as pg
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException


class ErrorDetail(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] = []


class ErrorResponse(BaseModel):
    error: ErrorBody


ERROR_RESPONSES = {
    401: {'model': ErrorResponse, 'description': 'Brak lub nieważny token'},
    403: {'model': ErrorResponse, 'description': 'Brak uprawnień'},
    404: {'model': ErrorResponse, 'description': 'Nie znaleziono'},
    409: {'model': ErrorResponse, 'description': 'Konflikt (UNIQUE)'},
    422: {'model': ErrorResponse, 'description': 'Błąd walidacji'},
}


class ApiError(Exception):
    """raise ApiError(403, "FORBIDDEN", "You are not an owner of venue 2.")"""

    def __init__(
        self, status: int, code: str, message: str, details: list[dict] | None = None
    ):
        self.status = status
        self.code = code
        self.message = message
        self.details = details or []


def error_json(
    status: int, code: str, message: str, details: list[dict] | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={'error': {'code': code, 'message': message, 'details': details or []}},
    )


SOURCES = {
    'body': 'Request body',
    'query': 'Query parameters',
    'path': 'Path parameters',
    'header': 'Headers',
    'cookie': 'Cookies',
}


def _field(loc: tuple) -> str:
    """("body", "scores", "sauce")         -> "scores.sauce"
    ("body", "days", 2, "close_time")   -> "days[2].close_time"
    ("body",)                           -> "body"  (brak całego body)"""
    parts = list(loc)
    if parts and parts[0] in SOURCES:
        source = parts.pop(0)
        if not parts:
            return source
    out = ''
    for p in parts:
        out += f'[{p}]' if isinstance(p, int) else ('.' if out else '') + str(p)
    return out


def _message(err: dict) -> str:
    msg = err['msg']
    return msg.removeprefix('Value error, ').removeprefix('Assertion failed, ')


UNIQUE_CODES = {
    'users_email_key': (
        'EMAIL_TAKEN',
        'An account with this email already exists.',
        'email',
    ),
    'users_display_name_key': (
        'DISPLAY_NAME_TAKEN',
        'This display name is taken.',
        'display_name',
    ),
    'reviews_user_id_venue_id_key': (
        'REVIEW_EXISTS',
        'You have already reviewed this venue.',
        'venue_id',
    ),
    'reports_review_id_reporter_id_key': (
        'REPORT_EXISTS',
        'You have already reported this review.',
        None,
    ),
    'venue_owners_user_id_venue_id_key': (
        'OWNER_EXISTS',
        'This user is already an owner of this venue.',
        None,
    ),
}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        errors = exc.errors()
        source = errors[0]['loc'][0] if errors and errors[0]['loc'] else 'body'
        details = [{'field': _field(e['loc']), 'message': _message(e)} for e in errors]
        return error_json(
            422,
            'VALIDATION_ERROR',
            f'{SOURCES.get(source, "Request")} is invalid.',
            details,
        )

    @app.exception_handler(ApiError)
    async def api_error_handler(request: Request, exc: ApiError):
        return error_json(exc.status, exc.code, exc.message, exc.details)

    @app.exception_handler(StarletteHTTPException)
    async def http_handler(request: Request, exc: StarletteHTTPException):
        codes = {
            401: 'UNAUTHORIZED',
            403: 'FORBIDDEN',
            404: 'NOT_FOUND',
            405: 'METHOD_NOT_ALLOWED',
        }
        message = exc.detail if isinstance(exc.detail, str) else 'Request failed.'
        return JSONResponse(
            status_code=exc.status_code,
            content={
                'error': {
                    'code': codes.get(exc.status_code, 'HTTP_ERROR'),
                    'message': message,
                    'details': [],
                }
            },
            headers=getattr(exc, 'headers', None),
        )

    @app.exception_handler(pg.UniqueViolation)
    async def unique_handler(request: Request, exc: pg.UniqueViolation):
        code, message, field = UNIQUE_CODES.get(
            exc.diag.constraint_name, ('CONFLICT', 'Resource already exists.', None)
        )  # type: ignore[arg-type]
        details = [{'field': field, 'message': 'Already exists.'}] if field else []
        return error_json(409, code, message, details)

    @app.exception_handler(pg.CheckViolation)
    async def check_handler(request: Request, exc: pg.CheckViolation):
        return error_json(
            422,
            'VALIDATION_ERROR',
            'Value violates a database constraint.',
            [
                {
                    'field': exc.diag.column_name
                    or exc.diag.constraint_name
                    or 'unknown',
                    'message': f'Constraint {exc.diag.constraint_name} failed.',
                }
            ],
        )

    @app.exception_handler(pg.ForeignKeyViolation)
    async def fk_handler(request: Request, exc: pg.ForeignKeyViolation):
        return error_json(
            422,
            'VALIDATION_ERROR',
            'Referenced resource does not exist.',
            [{'field': exc.diag.constraint_name or 'unknown', 'message': 'Not found.'}],
        )

    @app.exception_handler(pg.RaiseException)
    async def raise_handler(request: Request, exc: pg.RaiseException):
        return error_json(
            422,
            'VALIDATION_ERROR',
            exc.diag.message_primary or 'Database rejected the request.',
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(request: Request, exc: Exception):
        return error_json(500, 'INTERNAL_ERROR', 'Something went wrong.')
