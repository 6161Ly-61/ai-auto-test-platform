"""汇总报告接口。"""
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.response import APIError, ok
from app.core.settings import settings
from app.schemas.misc import ReportCreate
from app.services import report_service, service_common

router = APIRouter(prefix="/api")


@router.post("/reports")
def create_report(
    project_id: int,
    payload: ReportCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    report = report_service.create_report(db, project_id, payload.model_dump())
    return ok({"report_id": report.id, "status": report.status})


@router.get("/reports")
def list_reports(project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok([{
        "id": r.id, "project_id": r.project_id, "name": r.name,
        "status": r.status, "created_at": r.created_at,
    } for r in report_service.list_reports(db, project_id)])


@router.get("/reports/{report_id}")
def get_report(
    report_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    report = report_service.get_report(db, project_id, report_id)
    return ok({
        "id": report.id, "name": report.name, "status": report.status,
        "content_md": report.content_md, "created_at": report.created_at,
        "files": {
            "docx": report.file_path_docx, "md": report.file_path_md, "html": report.file_path_html
        },
    })


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: int,
    project_id: int,
    format: str = "docx",
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    report = report_service.get_report(db, project_id, report_id)
    field = {"docx": "file_path_docx", "md": "file_path_md", "html": "file_path_html"}.get(format)
    if not field:
        raise APIError(400, "不支持的导出格式")
    path_value = getattr(report, field)
    if not path_value:
        raise APIError(404, "该格式尚未生成", 404)
    path = Path(path_value)
    if not path.is_absolute():
        path = settings.report_dir / path
    if not path.exists():
        raise APIError(404, "报告文件不存在", 404)
    service_common.add_audit(db, user, "report_download", "summary_report", report.id, {"format": format})
    return FileResponse(str(path), filename=path.name)
