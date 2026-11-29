"""加密、鉴权、脱敏与域名安全校验。"""
import base64
import hashlib
import ipaddress
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from cryptography.fernet import Fernet
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.response import APIError
from app.core.settings import settings

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _fernet() -> Fernet:
    key = settings.encryption_key.encode()
    try:
        Fernet(key)
        normalized = key
    except Exception:
        digest = hashlib.sha256(key).digest()
        normalized = base64.urlsafe_b64encode(digest)
    return Fernet(normalized)


def encrypt(value: str | None) -> str | None:
    if value is None or value == "":
        return value
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str | None) -> str | None:
    if not value:
        return value
    try:
        return _fernet().decrypt(value.encode()).decode()
    except Exception:
        return value


def hash_password(password: str) -> str:
    return _pwd.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _pwd.verify(password, hashed)
    except Exception:
        return False


def create_token(user_id: int, username: str, role: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": str(user_id), "username": username, "role": role, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except JWTError as exc:
        raise APIError(401, "认证已失效，请重新登录", 401) from exc


_SENSITIVE_KEYS = re.compile(r"(password|token|secret|key|authorization|cookie)", re.I)


def mask_value(value: str) -> str:
    if len(value) <= 8:
        return "***"
    return f"{value[:3]}***{value[-3:]}"


def mask_mapping(data: dict) -> dict:
    """递归脱敏字典中的敏感键。"""
    if not isinstance(data, dict):
        return data
    result = {}
    for k, v in data.items():
        if _SENSITIVE_KEYS.search(str(k)):
            result[k] = mask_value(str(v)) if v not in (None, "") else v
        elif isinstance(v, dict):
            result[k] = mask_mapping(v)
        elif isinstance(v, list):
            result[k] = [mask_mapping(i) if isinstance(i, dict) else i for i in v]
        else:
            result[k] = v
    return result


def mask_text(text: str) -> str:
    if not text:
        return text
    text = re.sub(r"(?i)(Bearer\s+)[A-Za-z0-9._\-]+", r"\1***", text)
    text = re.sub(r"(?i)(\"?(?:password|token|secret|api[_-]?key)\"?\s*[:=]\s*\"?)([^\s,\"}]+)", r"\1***", text)
    return text


def validate_target_url(url: str) -> str:
    """域名白名单 + 内网地址拦截。"""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise APIError(400, "仅允许 http/https 地址")
    host = (parsed.hostname or "").lower()
    if not host:
        raise APIError(400, "目标地址缺少主机名")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise APIError(403, "禁止访问内网或本地地址")
    except ValueError:
        allowed = settings.allowed_domain_list
        if "*" not in allowed and not any(host == d or host.endswith("." + d) for d in allowed):
            raise APIError(403, f"域名 {host} 不在白名单内")
    return url
