"""用例、版本与评审记录表。"""
from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class TestCase(Base):
    __tablename__ = "test_cases"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(index=True, nullable=False)
    case_type: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    exec_engine: Mapped[str] = mapped_column(String(20), nullable=False)
    requirement_id: Mapped[int | None] = mapped_column(index=True)
    scene_id: Mapped[int | None] = mapped_column(index=True)
    api_info_id: Mapped[int | None] = mapped_column(index=True)
    case_name: Mapped[str] = mapped_column(String(200), nullable=False)
    precondition: Mapped[str | None] = mapped_column(Text)
    steps: Mapped[list | None] = mapped_column(JSON)
    expected: Mapped[str] = mapped_column(Text, nullable=False)
    assertions: Mapped[list | None] = mapped_column(JSON)
    priority: Mapped[str] = mapped_column(String(10), default="P2", index=True)
    tags: Mapped[list | None] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    depends_case_id: Mapped[int | None] = mapped_column(index=True)
    review_status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    current_version: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class CaseVersion(Base):
    __tablename__ = "case_versions"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(index=True, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    change_note: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class CaseReview(Base):
    __tablename__ = "case_reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(index=True, nullable=False)
    reviewer: Mapped[str] = mapped_column(String(50), nullable=False)
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
