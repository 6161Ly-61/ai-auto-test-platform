"""需求与页面场景 Schema。"""
from datetime import datetime

from pydantic import Field

from app.schemas.common import ORMModel


class RequirementCreate(ORMModel):
    text_content: str | None = None
    input_type: str = Field(default="text", pattern="^(text|file|mixed)$")


class RequirementOut(ORMModel):
    id: int
    project_id: int
    input_type: str
    status: str
    merged_content: str | None
    created_at: datetime


class SceneCreate(ORMModel):
    env_id: int | None = None
    url: str
    scene_name: str | None = None


class SceneOut(ORMModel):
    id: int
    project_id: int
    env_id: int | None
    scene_name: str
    url: str
    page_desc: str | None
    screenshot_path: str | None
    status: str
    created_at: datetime
