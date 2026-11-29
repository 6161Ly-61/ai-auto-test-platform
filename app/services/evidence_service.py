"""截图与报文证据管理。"""
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.response import APIError
from app.core.settings import settings
from app.models.result import APICaseResult, StepScreenshot, UICaseResult
from app.services.service_common import add_audit, ensure_project_access, get_or_404


def get_ui_result(db: Session, result_id: int) -> UICaseResult:
    return get_or_404(db, UICaseResult, result_id, "UI 结果")


def get_api_result(db: Session, result_id: int) -> APICaseResult:
    return get_or_404(db, APICaseResult, result_id, "接口结果")


def list_screenshots(db: Session, ui_result_id: int, include_deleted: bool = False):
    get_ui_result(db, ui_result_id)
    query = db.query(StepScreenshot).filter(StepScreenshot.ui_result_id == ui_result_id)
    if not include_deleted:
        query = query.filter(StepScreenshot.is_deleted == 0)
    return query.order_by(StepScreenshot.step_index).all()


def delete_screenshot(db: Session, screenshot_id: int, user: dict | None = None) -> None:
    shot = get_or_404(db, StepScreenshot, screenshot_id, "截图")
    path = Path(shot.screenshot_path)
    if not path.is_absolute():
        path = settings.screenshot_dir / path
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass
    shot.is_deleted = 1
    add_audit(db, user, "screenshot_delete", "step_screenshot", shot.id, {"path": shot.screenshot_path})
    db.commit()


def batch_delete_screenshots(db: Session, ui_result_id: int, ids: list[int], user: dict | None = None) -> int:
    shots = db.query(StepScreenshot).filter(
        StepScreenshot.ui_result_id == ui_result_id,
        StepScreenshot.id.in_(ids),
    ).all()
    for shot in shots:
        delete_screenshot(db, shot.id, user)
    return len(shots)


def api_result_detail(db: Session, result_id: int) -> dict:
    result = get_api_result(db, result_id)
    return {
        "id": result.id,
        "run_id": result.run_id,
        "case_id": result.case_id,
        "status": result.status,
        "request_url": result.request_url,
        "request_headers": result.request_headers,
        "request_body": result.request_body,
        "response_status": result.response_status,
        "response_body": result.response_body,
        "response_time_ms": result.response_time_ms,
        "assertion_detail": result.assertion_detail,
        "error_msg": result.error_msg,
    }
