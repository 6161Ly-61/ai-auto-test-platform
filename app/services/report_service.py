"""汇总报告管理：聚合由报告任务完成，统计数字不由模型编造。"""
from sqlalchemy.orm import Session

from app.models.report import SummaryReport
from app.services.requirement_service import safe_dispatch
from app.services.service_common import ensure_project_access, get_or_404


def create_report(db: Session, project_id: int, payload: dict) -> SummaryReport:
    from app.tasks.report_tasks import generate_report

    ensure_project_access(db, project_id)
    report = SummaryReport(
        project_id=project_id,
        name=payload.get("report_name") or f"汇总报告-{project_id}",
        scope_type=payload["scope_type"],
        scope_ids=payload.get("scope_ids") or [],
        status="pending",
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    safe_dispatch(db, "generate_report", project_id, generate_report, report.id, payload.get("export_formats", []))
    return report


def get_report(db: Session, project_id: int, report_id: int) -> SummaryReport:
    report = get_or_404(db, SummaryReport, report_id, "报告")
    ensure_project_access(db, project_id, report)
    return report


def list_reports(db: Session, project_id: int):
    ensure_project_access(db, project_id)
    return db.query(SummaryReport).filter(SummaryReport.project_id == project_id).order_by(
        SummaryReport.id.desc()
    ).all()
