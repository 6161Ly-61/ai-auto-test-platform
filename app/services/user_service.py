"""用户与认证服务。首次启动自动创建默认管理员。"""
from sqlalchemy.orm import Session

from app.core.response import APIError
from app.core.security import create_token, hash_password, verify_password
from app.models.user import User


def ensure_default_admin(db: Session) -> None:
    if db.query(User).filter(User.username == "admin").first():
        return
    db.add(User(
        username="admin",
        password_hash=hash_password("admin123"),
        display_name="系统管理员",
        role="admin",
        status="enabled",
    ))
    db.commit()


def authenticate(db: Session, username: str, password: str) -> dict:
    user = db.query(User).filter(User.username == username).first()
    if not user or user.status != "enabled" or not verify_password(password, user.password_hash):
        raise APIError(401, "用户名或密码错误", 401)
    return {
        "access_token": create_token(user.id, user.username, user.role),
        "token_type": "bearer",
        "role": user.role,
        "username": user.username,
    }


def create_user(db: Session, payload: dict) -> User:
    if db.query(User).filter(User.username == payload["username"]).first():
        raise APIError(400, "用户名已存在")
    user = User(
        username=payload["username"],
        password_hash=hash_password(payload["password"]),
        display_name=payload["display_name"],
        role=payload.get("role", "test_engineer"),
        status="enabled",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session):
    return db.query(User).order_by(User.id).all()
