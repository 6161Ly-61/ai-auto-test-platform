"""需求录入、AI 生成任务与页面场景接口。"""
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import ok
from app.models.generation import GenerationTask
from app.services import requirement_service
from app.tasks.generation_tasks import generate_cases, reanalyze_scene

router = APIRouter(prefix="/api")


@router.post("/projects/{project_id}/requirements")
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


@router.get("/requirements/{requirement_id}")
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


@router.post("/requirements/{requirement_id}/generate-cases")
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


@router.get("/generation-tasks/{task_id}")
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


@router.post("/projects/{project_id}/scenes")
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


@router.get("/projects/{project_id}/scenes")
def list_scenes(project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    from app.models.scene import TestScene

    return ok([{
        "id": s.id, "scene_name": s.scene_name, "url": s.url,
        "status": s.status, "screenshot_path": s.screenshot_path,
    } for s in db.query(TestScene).filter(TestScene.project_id == project_id).all()])


@router.post("/scenes/{scene_id}/re-analyze")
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
