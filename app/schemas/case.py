"""测试用例 Schema。"""
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import ORMModel

CaseStep = dict[str, Any]
Assertion = dict[str, Any]


class CaseCreate(ORMModel):
    case_name: str
    case_type: str = Field(pattern="^(ui|api)$")
    precondition: str | None = None
    steps: list[CaseStep] | None = None
    expected: str
    assertions: list[Assertion] | None = None
    priority: str = Field(default="P2", pattern="^(P0|P1|P2)$")
    tags: list[str] | None = None
    source: str = "manual"
    scene_id: int | None = None
    api_info_id: int | None = None
    requirement_id: int | None = None
    depends_case_id: int | None = None


class CaseUpdate(ORMModel):
    case_name: str | None = None
    precondition: str | None = None
    steps: list[CaseStep] | None = None
    expected: str | None = None
    assertions: list[Assertion] | None = None
    priority: str | None = None
    tags: list[str] | None = None
    depends_case_id: int | None = None
    change_note: str | None = None


class CaseReviewRequest(ORMModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    comment: str | None = None


class CaseOut(ORMModel):
    id: int
    project_id: int
    case_name: str
    case_type: str
    exec_engine: str
    expected: str
    priority: str
    review_status: str
    current_version: int
    tags: list[str] | None
    created_at: datetime
    updated_at: datetime
