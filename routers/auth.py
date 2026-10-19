from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)


class RegisterPayload(BaseModel):
    email: str
    password: str
    display_name: str


@router.post("/register")
def register(payload: RegisterPayload):
    return payload