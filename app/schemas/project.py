"""项目与环境 Schema。"""
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import ORMModel


class ProjectCreate(ORMModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None
    # 新建项目时顺手写进默认环境，让新手一次配好地址，无需理解"环境"概念
    web_base_url: str | None = None
    api_base_url: str | None = None
    api_doc_url: str | None = None


class ProjectUpdate(ORMModel):
    name: str | None = Field(default=None, max_length=100)
    description: str | None = None
    status: str | None = Field(default=None, pattern="^(enabled|disabled)$")
    web_base_url: str | None = None
    api_base_url: str | None = None
    api_doc_url: str | None = None


class ProjectOut(ORMModel):
    id: int
    name: str
    description: str | None
    status: str
    created_at: datetime
    updated_at: datetime


class EnvironmentCreate(ORMModel):
    env_name: str
    web_base_url: str | None = None
    api_base_url: str | None = None
    headless: int = 1
    timeout: int = 30
    default_account: dict[str, Any] | None = None
    env_vars: dict[str, Any] | None = None
    extra_headers: dict[str, Any] | None = None
    proxy: str | None = None
    ssl_verify: int = 1
    remark: str | None = None


class EnvironmentUpdate(ORMModel):
    env_name: str | None = None
    web_base_url: str | None = None
    api_base_url: str | None = None
    headless: int | None = None
    timeout: int | None = None
    default_account: dict[str, Any] | None = None
    env_vars: dict[str, Any] | None = None
    extra_headers: dict[str, Any] | None = None
    proxy: str | None = None
    ssl_verify: int | None = None
    remark: str | None = None


class EnvironmentOut(ORMModel):
    id: int
    project_id: int
    env_name: str
    web_base_url: str | None
    api_base_url: str | None
    headless: int
    timeout: int
    ssl_verify: int
    created_at: datetime
