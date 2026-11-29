"""缺陷、报告、生成任务与看板 Schema。"""
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import ORMModel


class DefectCreate(ORMModel):
    case_result_id: int
    result_type: str = Field(pattern="^(ui|api)$")
    title: str
    description: str | None = None


class DefectUpdate(ORMModel):
    status: str | None = Field(default=None, pattern="^(new|fixed|retesting|closed)$")
    assignee: str | None = None
    title: str | None = None


class DefectOut(ORMModel):
    id: int
    project_id: int
    title: str
    status: str
    assignee: str | None
    created_at: datetime


class ReportCreate(ORMModel):
    scope_type: str = Field(pattern="^(project|selected_runs|selected_cases)$")
    scope_ids: list[int] = Field(default_factory=list)
    export_formats: list[str] = Field(default_factory=lambda: ["docx", "md", "html"])
    report_name: str | None = None


class ReportOut(ORMModel):
    id: int
    project_id: int
    name: str
    status: str
    content_md: str | None
    created_at: datetime


class GenerationTaskOut(ORMModel):
    id: int
    project_id: int
    task_type: str
    status: str
    error_msg: str | None
    created_at: datetime


class DashboardQuery(ORMModel):
    days: int = Field(default=30, ge=1, le=365)
    env_id: int | None = None
