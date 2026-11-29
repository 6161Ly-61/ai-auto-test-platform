"""通用依赖：认证、角色、项目归属校验。"""
from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.response import APIError
from app.core.security import decode_token

ROLE_HIERARCHY = {"test_engineer": 1, "test_lead": 2, "admin": 3}


def get_current_user(authorization: str | None = Header(default=None)) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise APIError(401, "未认证", 401)
    payload = decode_token(authorization.split(" ", 1)[1].strip())
    return {
        "id": int(payload.get("sub", 0)),
        "username": payload.get("username", ""),
        "role": payload.get("role", "test_engineer"),
    }


def require_role(role: str):
    def checker(user: dict = Depends(get_current_user)) -> dict:
        if ROLE_HIERARCHY.get(user["role"], 0) < ROLE_HIERARCHY.get(role, 99):
            raise APIError(403, "无权限执行该操作", 403)
        return user

    return checker


def ensure_project(db: Session, project_id: int) -> None:
    from app.models.project import Project

    project = db.get(Project, project_id)
    if not project:
        raise APIError(404, "项目不存在", 404)
    if project.status != "enabled":
        raise APIError(403, "项目已停用", 403)
