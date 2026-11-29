"""认证与用户 Schema。"""
from datetime import datetime

from pydantic import Field

from app.schemas.common import ORMModel


class LoginRequest(ORMModel):
    username: str
    password: str


class TokenResponse(ORMModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str


class UserCreate(ORMModel):
    username: str
    password: str
    display_name: str
    role: str = Field(default="test_engineer", pattern="^(admin|test_lead|test_engineer)$")


class UserOut(ORMModel):
    id: int
    username: str
    display_name: str
    role: str
    status: str
    created_at: datetime
