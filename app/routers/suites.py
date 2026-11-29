"""测试套件接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.response import ok
from app.models.suite import SuiteItem
from app.services import suite_service

router = APIRouter(prefix="/api", tags=["测试套件"])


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


@router.get("/projects/{project_id}/suites", summary="查看套件列表", description="列出项目下所有测试套件及其包含的用例。")
def list_suites(project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok([suite_out(db, s) for s in suite_service.list_suites(db, project_id)])


@router.post("/projects/{project_id}/suites", summary="新建套件", description="创建一个测试套件，用于把多条用例组合执行。")
def create_suite(
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    suite = suite_service.create_suite(db, project_id, payload)
    return ok(suite_out(db, suite))


@router.put("/suites/{suite_id}", summary="修改套件", description="修改测试套件的名称与类型。")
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


@router.put("/suites/{suite_id}/items", summary="配置套件用例", description="设置套件包含哪些用例、执行顺序与失败处理策略。")
def update_items(
    suite_id: int,
    project_id: int,
    items: list[dict],
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    suite = suite_service.update_items(db, project_id, suite_id, items)
    return ok(suite_out(db, suite))
