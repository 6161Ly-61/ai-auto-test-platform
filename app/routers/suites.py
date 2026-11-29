"""测试套件接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.response import ok
from app.models.suite import SuiteItem
from app.services import suite_service

router = APIRouter(prefix="/api")


def suite_out(db: Session, suite) -> dict:
    items = db.query(SuiteItem).filter(SuiteItem.suite_id == suite.id).order_by(SuiteItem.sort_order).all()
    return {
        "id": suite.id,
        "project_id": suite.project_id,
        "name": suite.name,
        "suite_type": suite.suite_type,
        "items": [{
            "case_id": i.case_id, "sort_order": i.sort_order,
            "depends_case_id": i.depends_case_id, "failure_policy": i.failure_policy,
        } for i in items],
        "created_at": suite.created_at,
    }


@router.get("/projects/{project_id}/suites")
def list_suites(project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok([suite_out(db, s) for s in suite_service.list_suites(db, project_id)])


@router.post("/projects/{project_id}/suites")
def create_suite(
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    suite = suite_service.create_suite(db, project_id, payload)
    return ok(suite_out(db, suite))


@router.put("/suites/{suite_id}")
def update_suite(
    suite_id: int,
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    suite = suite_service.get_suite(db, project_id, suite_id)
    for key in ("name", "suite_type"):
        if key in payload:
            setattr(suite, key, payload[key])
    db.commit()
    return ok(suite_out(db, suite))


@router.put("/suites/{suite_id}/items")
def update_items(
    suite_id: int,
    project_id: int,
    items: list[dict],
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    suite = suite_service.update_items(db, project_id, suite_id, items)
    return ok(suite_out(db, suite))
