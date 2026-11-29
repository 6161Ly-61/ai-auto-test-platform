"""测试用例管理接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import page, ok
from app.schemas.case import CaseCreate, CaseReviewRequest, CaseUpdate
from app.schemas.common import PageParams
from app.services import case_service, requirement_service
from app.tasks.generation_tasks import generate_ui_cases

router = APIRouter(prefix="/api")


@router.get("/projects/{project_id}/cases")
def list_cases(
    project_id: int,
    case_type: str | None = None,
    review_status: str | None = None,
    tag: str | None = None,
    params: PageParams = Depends(),
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    items, total = case_service.list_cases(
        db, project_id, case_type, review_status, tag, params.page, params.page_size
    )
    return page([{
        "id": c.id, "project_id": c.project_id, "case_name": c.case_name,
        "case_type": c.case_type, "exec_engine": c.exec_engine, "expected": c.expected,
        "priority": c.priority, "tags": c.tags, "review_status": c.review_status,
        "current_version": c.current_version, "created_at": c.created_at, "updated_at": c.updated_at,
    } for c in items], total, params.page, params.page_size)


@router.post("/projects/{project_id}/cases")
def create_case(
    project_id: int,
    payload: CaseCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    case = case_service.create_case(db, project_id, payload)
    return ok({"id": case.id, "name": case.case_name, "version": case.current_version})


@router.post("/projects/{project_id}/cases/generate")
def generate_cases(
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    task = requirement_service.safe_dispatch(
        db, "case_gen", project_id, generate_ui_cases, project_id, payload
    )
    return ok({"task_id": task.id, "status": task.status})


@router.put("/cases/{case_id}")
def update_case(
    case_id: int,
    project_id: int,
    payload: CaseUpdate,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    case = case_service.update_case(db, project_id, case_id, payload)
    return ok({"id": case.id, "version": case.current_version})


@router.get("/cases/{case_id}/versions")
def list_versions(
    case_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    versions = case_service.list_versions(db, project_id, case_id)
    return ok([{
        "id": v.id, "version": v.version, "snapshot": v.snapshot,
        "change_note": v.change_note, "created_at": v.created_at,
    } for v in versions])


@router.post("/cases/{case_id}/rollback")
def rollback_case(
    case_id: int,
    project_id: int,
    version: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    case = case_service.rollback_case(db, project_id, case_id, version)
    return ok({"id": case.id, "version": case.current_version})


@router.post("/cases/{case_id}/review")
def review_case(
    case_id: int,
    project_id: int,
    payload: CaseReviewRequest,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("test_lead")),
):
    case = case_service.review_case(db, project_id, case_id, payload, user["username"])
    return ok({"id": case.id, "review_status": case.review_status})
