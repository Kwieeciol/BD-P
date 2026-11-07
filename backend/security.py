from __future__ import annotations
from typing import TypedDict, cast

import os
import jwt
import asyncpg
from utils import get_conn
from errors import ApiError
from fastapi import Depends
from dotenv import load_dotenv
from pwdlib import PasswordHash
from datetime import datetime, timezone, timedelta
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

load_dotenv()

password_hash = PasswordHash.recommended()
DUMMY = password_hash.hash('DUMMY')


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str | None) -> bool:
    return password_hash.verify(password, hashed or DUMMY) and hashed is not None


SECRET_KEY = os.environ['JWT_SECRET']
ALGORITHM = 'HS256'
EXPIRES_MINUTES = 60

bearer = HTTPBearer(auto_error=False)


def create_access_token(user_id: int, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        'sub': str(user_id),
        'role': role,
        'iat': now,
        'exp': now + timedelta(minutes=EXPIRES_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


class TokenUser(TypedDict):
    id: int
    role: str
    display_name: str
    is_active: bool


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    conn: asyncpg.Connection = Depends(get_conn),
) -> TokenUser:
    if creds is None:
        raise ApiError(401, 'UNAUTHORIZED', 'Missing access token.')

    try:
        payload = jwt.decode(creds.credentials, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise ApiError(401, 'UNAUTHORIZED', 'Access token has expired.')
    except jwt.InvalidTokenError:
        raise ApiError(401, 'UNAUTHORIZED', 'Invalid access token.')

    user = await conn.fetchrow(
        (
            'SELECT u.id, u.display_name, u.is_active, r.name as role '
            'FROM users u JOIN roles r ON u.role_id = r.id '
            'WHERE u.id = $1;'
        ),
        int(payload['sub']),
    )

    if user is None:
        raise ApiError(401, 'UNAUTHORIZED', 'User no longer exists.')
    if not user['is_active']:
        raise ApiError(403, 'ACCOUNT_INACTIVE', 'This account has been deactivated.')
    return cast(TokenUser, dict(user))


async def get_optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    conn: asyncpg.Connection = Depends(get_conn),
):
    if creds is None:
        return None  # gość: brak nagłówka Authorization
    return await get_current_user(creds, conn)


def require_role(*roles: str):
    async def checker(user=Depends(get_current_user)):
        if user['role'] not in roles:
            raise ApiError(403, 'FORBIDDEN', 'You do not have permissions to do this.')
        return user

    return checker


require_admin = require_role('admin')
