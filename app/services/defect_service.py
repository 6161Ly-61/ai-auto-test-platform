"""缺陷跟踪与复测。"""
from sqlalchemy.orm import Session

from app.core.response import APIError
from app.models.defect import Defect
from app.models.result import APICaseResult, UICaseResult
from app.models.run import TestRun
from app.models._enums import DEFECT_STATUS_CHOICES
from app.services.service_common import add_audit, ensure_project_access, get_or_404


def create_defect(db: Session, project_id: int, user: dict, payload: dict) -> Defect:
    ensure_project_access(db, project_id)
    result_type = payload["result_type"]
    model = UICaseResult if result_type == "ui" else APICaseResult
    result = get_or_404(db, model, payload["case_result_id"], "用例结果")
    run = get_or_404(db, TestRun, result.run_id, "执行批次")
    ensure_project_access(db, project_id, run)

    evidence = []
    if result_type == "ui":
        from app.models.result import StepScreenshot

        shots = db.query(StepScreenshot).filter(
            StepScreenshot.ui_result_id == result.id, StepScreenshot.is_deleted == 0
        ).all()
        evidence = [s.screenshot_path for s in shots]
        if result.final_snapshot_path:
            evidence.append(result.final_snapshot_path)

    defect = Defect(
        project_id=project_id,
        case_result_id=result.id,
        result_type=result_type,
        title=payload["title"],
        description=payload.get("description") or (
            getattr(result, "llm_comment", None) or getattr(result, "error_msg", None) or ""
        ),
        evidence_paths=evidence,
        status="new",
    )
    db.add(defect)
    db.flush()
    add_audit(db, user, "defect_create", "defect", defect.id)
    db.commit()
    db.refresh(defect)
    return defect


def update_defect(db: Session, project_id: int, defect_id: int, payload: dict, user: dict) -> Defect:
    defect = get_or_404(db, Defect, defect_id, "缺陷")
    ensure_project_access(db, project_id, defect)
    for key, value in payload.items():
        if key == "status" and value not in DEFECT_STATUS_CHOICES:
            raise APIError(400, "非法缺陷状态")
        setattr(defect, key, value)
    add_audit(db, user, "defect_transition", "defect", defect.id, payload)
    db.commit()
    db.refresh(defect)
    return defect


def list_defects(db: Session, project_id: int, status: str | None = None, assignee: str | None = None):
    ensure_project_access(db, project_id)
    query = db.query(Defect).filter(Defect.project_id == project_id)
    if status:
        query = query.filter(Defect.status == status)
    if assignee:
        query = query.filter(Defect.assignee == assignee)
    return query.order_by(Defect.id.desc()).all()


def retest_defect(db: Session, project_id: int, defect_id: int) -> dict:
    from app.services.run_service import create_run

    defect = get_or_404(db, Defect, defect_id, "缺陷")
    ensure_project_access(db, project_id, defect)
    model = UICaseResult if defect.result_type == "ui" else APICaseResult
    result = get_or_404(db, model, defect.case_result_id, "用例结果")
    # 复用原批次环境，避免依赖调用方传入 env_id
    original = get_or_404(db, TestRun, result.run_id, "执行批次")
    new_run, _task = create_run(db, project_id, {
        "env_id": original.env_id,
        "case_ids": [result.case_id],
        "screenshot_enabled": original.screenshot_enabled,
    })
    defect.status = "retesting"
    defect.retest_run_id = new_run.id
    db.commit()
    return {"defect_id": defect.id, "run_id": new_run.id}
