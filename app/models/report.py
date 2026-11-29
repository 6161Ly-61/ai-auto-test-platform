"""汇总报告表。"""
from datetime import datetime

from sqlalchemy import DateTime, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class SummaryReport(Base):
    __tablename__ = "test_summary_reports"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    scope_type: Mapped[str] = mapped_column(String(20), nullable=False)
    scope_ids: Mapped[list] = mapped_column(JSON, nullable=False)
    content_md: Mapped[str | None] = mapped_column(Text)
    file_path_docx: Mapped[str | None] = mapped_column(String(255))
    file_path_md: Mapped[str | None] = mapped_column(String(255))
    file_path_html: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
