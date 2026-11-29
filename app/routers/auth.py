"""认证与用户管理接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import ok
from app.schemas.auth import LoginRequest, UserCreate
from app.services import user_service

router = APIRouter(prefix="/api")


@router.post("/auth/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    return ok(user_service.authenticate(db, payload.username, payload.password))


@router.get("/auth/me")
def me(user: dict = Depends(get_current_user)):
    return ok(user)


@router.get("/users")
def list_users(
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    return ok([{
        "id": u.id, "username": u.username, "display_name": u.display_name,
        "role": u.role, "status": u.status, "created_at": u.created_at,
    } for u in user_service.list_users(db)])


@router.post("/users")
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    user = user_service.create_user(db, payload.model_dump())
    return ok({
        "id": user.id, "username": user.username, "display_name": user.display_name,
        "role": user.role, "status": user.status, "created_at": user.created_at,
    })
