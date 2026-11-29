"""缺陷跟踪接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import ok
from app.services import defect_service

router = APIRouter(prefix="/api", tags=["缺陷跟踪"])


@router.post("/defects", summary="登记缺陷", description="根据失败的测试结果创建一条缺陷记录。")
def create_defect(
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    defect = defect_service.create_defect(db, project_id, user, payload)
    return ok({"id": defect.id, "title": defect.title, "status": defect.status})


@router.get("/defects", summary="查看缺陷列表", description="查询缺陷列表，支持按状态和负责人筛选。")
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


@router.put("/defects/{defect_id}", summary="修改缺陷", description="修改缺陷的状态、负责人、描述等信息。")
def update_defect(
    defect_id: int,
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    defect = defect_service.update_defect(db, project_id, defect_id, payload, user)
    return ok({"id": defect.id, "status": defect.status})


@router.post("/defects/{defect_id}/retest", summary="缺陷复测", description="对该缺陷发起复测，自动创建一次新的执行批次。")
def retest_defect(
    defect_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    return ok(defect_service.retest_defect(db, project_id, defect_id))
