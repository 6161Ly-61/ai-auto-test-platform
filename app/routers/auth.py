"""认证与用户管理接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import ok
from app.schemas.auth import LoginRequest, UserCreate
from app.services import user_service

router = APIRouter(prefix="/api", tags=["认证与用户"])


@router.post("/auth/login", summary="用户登录", description="使用用户名和密码登录，成功时返回访问令牌（token）。")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    return ok(user_service.authenticate(db, payload.username, payload.password))


@router.get("/auth/me", summary="查看当前用户", description="根据令牌返回当前登录用户的账号、角色等信息。")
def me(user: dict = Depends(get_current_user)):
    return ok(user)


@router.get("/users", summary="查看用户列表", description="列出系统中所有用户。仅管理员可用。")
def list_users(
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    return ok([{
        "id": u.id, "username": u.username, "display_name": u.display_name,
        "role": u.role, "status": u.status, "created_at": u.created_at,
    } for u in user_service.list_users(db)])


@router.post("/users", summary="新建用户", description="创建一个新用户账号并设置角色。仅管理员可用。")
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
