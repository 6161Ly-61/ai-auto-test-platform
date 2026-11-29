"""需求录入、AI 生成任务与页面场景接口。"""
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import ok
from app.models.generation import GenerationTask
from app.services import requirement_service
from app.tasks.generation_tasks import generate_cases, reanalyze_scene

router = APIRouter(prefix="/api", tags=["需求与场景"])


@router.post("/projects/{project_id}/requirements", summary="提交需求", description="以文字或附件形式提交需求文档，并自动触发 AI 需求分析。")
def submit_requirement(
    project_id: int,
    text_content: str | None = None,
    files: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    req = requirement_service.create_requirement(db, project_id, text_content, files)
    task = requirement_service.safe_dispatch(
        db, "requirement_analysis", project_id, generate_cases, req.id
    )
    return ok({
        "requirement_id": req.id,
        "status": req.status,
        "task_id": task.id,
        "case_count": 0,
    })


@router.get("/requirements/{requirement_id}", summary="查看需求详情", description="查看某条需求的解析结果、原文和附件信息。")
def get_requirement(
    requirement_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    req = requirement_service.get_requirement(db, project_id, requirement_id)
    return ok({
        "id": req.id, "project_id": req.project_id, "input_type": req.input_type,
        "status": req.status, "merged_content": req.merged_content,
        "attachments": req.attachments, "created_at": req.created_at,
    })


@router.post("/requirements/{requirement_id}/generate-cases", summary="按需求生成用例", description="基于已分析的需求异步生成测试用例。需测试负责人及以上角色。")
def generate_from_requirement(
    requirement_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    requirement_service.get_requirement(db, project_id, requirement_id)
    task = requirement_service.safe_dispatch(
        db, "case_gen", project_id, generate_cases, requirement_id
    )
    return ok({"task_id": task.id, "status": task.status})


@router.get("/generation-tasks/{task_id}", summary="查询生成任务", description="查询 AI 生成任务的进度、结果或错误信息。")
def get_task(
    task_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    task = db.get(GenerationTask, task_id)
    if not task or task.project_id != project_id:
        from app.core.response import APIError
        raise APIError(404, "任务不存在", 404)
    return ok({
        "id": task.id, "task_type": task.task_type, "status": task.status,
        "result": task.result, "error_msg": task.error_msg, "created_at": task.created_at,
    })


@router.post("/projects/{project_id}/scenes", summary="新建页面场景", description="登记一个待识别的页面场景（URL 与名称）。")
def create_scene(
    project_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    scene = requirement_service.create_scene(
        db, project_id, payload.get("env_id"), payload["url"], payload.get("scene_name")
    )
    return ok({
        "id": scene.id, "scene_name": scene.scene_name, "url": scene.url, "status": scene.status
    })


@router.get("/projects/{project_id}/scenes", summary="查看场景列表", description="列出该项目下已登记的所有页面场景。")
def list_scenes(project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    from app.models.scene import TestScene

    return ok([{
        "id": s.id, "scene_name": s.scene_name, "url": s.url,
        "status": s.status, "screenshot_path": s.screenshot_path,
    } for s in db.query(TestScene).filter(TestScene.project_id == project_id).all()])


@router.post("/scenes/{scene_id}/re-analyze", summary="重新识别场景", description="重新用 AI 分析该页面场景并更新识别结果。")
def re_analyze_scene(
    scene_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    task = requirement_service.safe_dispatch(
        db, "scene_recognize", project_id, reanalyze_scene, scene_id
    )
    return ok({"task_id": task.id, "status": task.status})
