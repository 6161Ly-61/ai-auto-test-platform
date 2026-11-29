"""测试用例管理接口。"""
from urllib.parse import quote

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import page, ok
from app.schemas.case import CaseCreate, CaseReviewRequest, CaseUpdate
from app.schemas.common import PageParams
from app.services import case_service, export_service, requirement_service
from app.tasks.generation_tasks import generate_ui_cases

router = APIRouter(prefix="/api", tags=["测试用例"])


@router.get("/projects/{project_id}/cases", summary="查看用例列表", description="分页查询用例，支持按类型、评审状态、标签筛选。")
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


@router.get("/projects/{project_id}/cases/export", summary="导出用例Excel",
            description="把当前项目的测试用例导出为 Excel 文件，可直接用 Excel 打开。")
def export_cases(
    project_id: int,
    case_type: str | None = None,
    review_status: str | None = None,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    items, _ = case_service.list_cases(db, project_id, case_type, review_status, None, 1, 10000)
    data = export_service.cases_to_xlsx(items)
    filename = quote(export_service.export_filename())
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{filename}"},
    )


@router.post("/projects/{project_id}/cases", summary="新建用例", description="手动创建一条测试用例。")
def create_case(
    project_id: int,
    payload: CaseCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    case = case_service.create_case(db, project_id, payload)
    return ok({"id": case.id, "name": case.case_name, "version": case.current_version})


@router.post("/projects/{project_id}/cases/generate", summary="AI 生成用例", description="基于项目需求异步生成 UI 测试用例。需测试负责人及以上角色。")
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


@router.put("/cases/{case_id}", summary="修改用例", description="修改用例内容，系统会自动保存一个历史版本。")
def update_case(
    case_id: int,
    project_id: int,
    payload: CaseUpdate,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    case = case_service.update_case(db, project_id, case_id, payload)
    return ok({"id": case.id, "version": case.current_version})


@router.delete("/cases/{case_id}", summary="删除用例", description="删除一条测试用例，同时清掉它的历史版本、评审记录和套件归属。已有执行记录的用例不可删除（保留测试报告数据）。")
def delete_case(
    case_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    case_service.delete_case(db, project_id, case_id)
    return ok({"deleted": True})


@router.get("/cases/{case_id}/versions", summary="查看用例版本", description="列出该用例的所有历史版本快照。")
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


@router.post("/cases/{case_id}/rollback", summary="回滚用例版本", description="将用例恢复到指定的历史版本。")
def rollback_case(
    case_id: int,
    project_id: int,
    version: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    case = case_service.rollback_case(db, project_id, case_id, version)
    return ok({"id": case.id, "version": case.current_version})


@router.post("/cases/{case_id}/review", summary="评审用例", description="通过或驳回用例；只有评审通过的用例才能执行。")
def review_case(
    case_id: int,
    project_id: int,
    payload: CaseReviewRequest,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("test_lead")),
):
    case = case_service.review_case(db, project_id, case_id, payload, user["username"])
    return ok({"id": case.id, "review_status": case.review_status})
