from pydantic import BaseModel
from fastapi import APIRouter, Request

router = APIRouter(prefix='/auth', tags=['auth'])


class RegisterPayload(BaseModel):
    email: str
    password: str
    display_name: str


@router.post('/register')
def register(payload: RegisterPayload, request: Request):
    return payload
