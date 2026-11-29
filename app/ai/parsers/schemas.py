"""AI 输出 Pydantic 模型：所有模型输出必须经此校验。"""
from typing import Any, Literal

from pydantic import BaseModel, Field


class RequirementAnalysis(BaseModel):
    module: str = ""
    objective: str = ""
    business_rules: list[str] = Field(default_factory=list)
    test_points: list[str] = Field(default_factory=list)
    preconditions: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)


class CaseStep(BaseModel):
    step: str


class GeneratedCase(BaseModel):
    case_name: str
    precondition: str = ""
    steps: list[CaseStep] = Field(default_factory=list)
    expected: str = ""
    priority: Literal["P0", "P1", "P2"] = "P2"
    tags: list[str] = Field(default_factory=list)


class CaseList(BaseModel):
    cases: list[GeneratedCase] = Field(default_factory=list)


class ApiExtractor(BaseModel):
    name: str = ""
    path: str = ""
    source: Literal["jsonpath", "jmespath", "regex"] = "jsonpath"
    target_var: str = ""


class ApiDefinition(BaseModel):
    name: str
    method: Literal["GET", "POST", "PUT", "DELETE", "PATCH"] = "GET"
    path: str
    headers: dict[str, Any] = Field(default_factory=dict)
    query_params: dict[str, Any] = Field(default_factory=dict)
    body_type: str = "none"
    body_content: Any = None
    extractors: list[ApiExtractor] = Field(default_factory=list)


class ApiCase(BaseModel):
    api_index: int = 0
    case_name: str
    scenario: str = "正向"
    request_overrides: dict[str, Any] = Field(default_factory=dict)
    assertions: list[dict[str, Any]] = Field(default_factory=list)
    priority: Literal["P0", "P1", "P2"] = "P2"
    expected: str = ""


class ApiDocResult(BaseModel):
    collection_name: str = "AI 生成集合"
    apis: list[ApiDefinition] = Field(default_factory=list)
    cases: list[ApiCase] = Field(default_factory=list)


class SceneElement(BaseModel):
    type: str = ""
    label: str = ""


class SceneRecognition(BaseModel):
    scene_name: str = ""
    page_type: str = ""
    elements: list[SceneElement] = Field(default_factory=list)
    test_points: list[str] = Field(default_factory=list)
    visible_text_summary: str = ""


class UIAssertion(BaseModel):
    status: Literal["passed", "failed", "pending_review"] = "pending_review"
    comment: str = ""
    failure_reason: str = ""
    evidence: list[str] = Field(default_factory=list)


class FailureAnalysis(BaseModel):
    failure_type: Literal[
        "param_error", "auth_error", "not_found",
        "server_error", "timeout", "assertion_mismatch",
    ] = "server_error"
    analysis: str = ""
    defect_title: str = ""
    repro_steps: list[str] = Field(default_factory=list)
    suggestion: str = ""
