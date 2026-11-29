"""接口集合、接口定义与导入 Schema。"""
from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import ORMModel


class CollectionCreate(ORMModel):
    name: str
    description: str | None = None


class ApiInfoCreate(ORMModel):
    name: str
    method: str = Field(pattern="^(GET|POST|PUT|DELETE|PATCH)$")
    path: str
    headers: dict[str, Any] | None = None
    query_params: dict[str, Any] | None = None
    body_type: str = "none"
    body_content: str | None = None
    extractors: list[dict[str, Any]] | None = None


class ApiImportRequest(ORMModel):
    source: str = Field(pattern="^(openapi_file|openapi_url|paste)$")
    location: str | None = None
    collection_name: str | None = None
    content: str | None = None


class ApiOut(ORMModel):
    id: int
    collection_id: int
    name: str
    method: str
    path: str
    created_at: datetime


class CollectionOut(ORMModel):
    id: int
    project_id: int
    name: str
    source: str
    status: str
    created_at: datetime
