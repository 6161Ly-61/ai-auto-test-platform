"""执行、套件与结果 Schema。"""
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import ORMModel


class SuiteCreate(ORMModel):
    name: str
    suite_type: str = Field(pattern="^(smoke|regression|api_only|mixed)$")
    items: list[dict[str, Any]] = Field(default_factory=list)


class RunCreate(ORMModel):
    env_id: int | None = None
    suite_id: int | None = None
    case_ids: list[int] = Field(default_factory=list)
    screenshot_enabled: int = 1


class RunOut(ORMModel):
    id: int
    project_id: int
    env_id: int
    status: str
    total: int
    passed: int
    failed: int
    blocked: int
    error: int
    created_at: datetime


class CaseResultOut(ORMModel):
    id: int
    case_id: int
    status: str
    created_at: datetime
    detail: dict[str, Any] | None = None


class ScreenshotOut(ORMModel):
    id: int
    step_index: int
    step_desc: str | None
    screenshot_path: str
    is_deleted: int
