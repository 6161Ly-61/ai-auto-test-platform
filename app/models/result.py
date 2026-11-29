"""UI / 接口用例结果与分步截图表。"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class UICaseResult(Base):
    __tablename__ = "ui_case_results"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(index=True, nullable=False)
    case_id: Mapped[int] = mapped_column(index=True, nullable=False)
    case_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    env_snapshot: Mapped[dict | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    actual: Mapped[str | None] = mapped_column(Text)
    llm_comment: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float | None] = mapped_column(Numeric(3, 2))
    final_snapshot_path: Mapped[str | None] = mapped_column(String(255))
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class APICaseResult(Base):
    __tablename__ = "api_case_results"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    run_id: Mapped[int] = mapped_column(index=True, nullable=False)
    case_id: Mapped[int] = mapped_column(index=True, nullable=False)
    case_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    request_url: Mapped[str | None] = mapped_column(Text)
    request_headers: Mapped[dict | None] = mapped_column(JSON)
    request_body: Mapped[str | None] = mapped_column(Text)
    response_status: Mapped[int | None] = mapped_column(Integer)
    response_body: Mapped[str | None] = mapped_column(Text)
    response_time_ms: Mapped[int | None] = mapped_column(Integer)
    assertion_detail: Mapped[list | None] = mapped_column(JSON)
    error_msg: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class StepScreenshot(Base):
    __tablename__ = "step_screenshots"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    ui_result_id: Mapped[int] = mapped_column(index=True, nullable=False)
    step_index: Mapped[int] = mapped_column(Integer, nullable=False)
    step_desc: Mapped[str | None] = mapped_column(Text)
    screenshot_path: Mapped[str] = mapped_column(String(255), nullable=False)
    is_deleted: Mapped[int] = mapped_column(Integer, default=0, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
