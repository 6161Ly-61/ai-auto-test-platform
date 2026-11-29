"""缺陷跟踪接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import ok
from app.services import defect_service

router = APIRouter(prefix="/api")


@router.post("/defects")
def create_defect(
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    defect = defect_service.create_defect(db, project_id, user, payload)
    return ok({"id": defect.id, "title": defect.title, "status": defect.status})


@router.get("/defects")
def list_defects(
    project_id: int,
    status: str | None = None,
    assignee: str | None = None,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    return ok([{
        "id": d.id, "project_id": d.project_id, "title": d.title,
        "status": d.status, "assignee": d.assignee, "created_at": d.created_at,
    } for d in defect_service.list_defects(db, project_id, status, assignee)])


@router.put("/defects/{defect_id}")
def update_defect(
    defect_id: int,
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    defect = defect_service.update_defect(db, project_id, defect_id, payload, user)
    return ok({"id": defect.id, "status": defect.status})


@router.post("/defects/{defect_id}/retest")
def retest_defect(
    defect_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    return ok(defect_service.retest_defect(db, project_id, defect_id))
