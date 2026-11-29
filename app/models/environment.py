"""环境配置表。敏感字段加密存储。"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Environment(Base):
    __tablename__ = "environments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(index=True, nullable=False)
    env_name: Mapped[str] = mapped_column(String(50), nullable=False)
    web_base_url: Mapped[str | None] = mapped_column(String(255))
    api_base_url: Mapped[str | None] = mapped_column(String(255))
    headless: Mapped[int] = mapped_column(Integer, default=1)
    timeout: Mapped[int] = mapped_column(Integer, default=30)
    default_account: Mapped[dict | None] = mapped_column(JSON)  # 加密后的 username/password
    env_vars: Mapped[dict | None] = mapped_column(JSON)
    extra_headers: Mapped[dict | None] = mapped_column(JSON)
    proxy: Mapped[str | None] = mapped_column(String(255))
    ssl_verify: Mapped[int] = mapped_column(Integer, default=1)
    remark: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
