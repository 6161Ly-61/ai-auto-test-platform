"""执行批次、结果与证据接口。"""
from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_role
from app.core.response import APIError, ok, page
from app.schemas.common import PageParams
from app.schemas.run import RunCreate
from app.services import evidence_service, run_service

router = APIRouter(prefix="/api", tags=["执行与证据"])


@router.post("/runs", summary="发起执行", description="按用例或测试套件发起一次异步测试执行。需测试负责人及以上角色。")
def create_run(
    payload: RunCreate,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    run, task = run_service.create_run(db, project_id, payload.model_dump())
    return ok({"run_id": run.id, "status": run.status, "task_id": task.id})


@router.get("/runs", summary="查看执行记录", description="分页查询历史执行批次及其通过、失败统计。")
def list_runs(
    project_id: int,
    params: PageParams = Depends(),
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    items, total = run_service.list_runs(db, project_id, params.page, params.page_size)
    return page([{
        "id": r.id, "project_id": r.project_id, "env_id": r.env_id,
        "status": r.status, "total": r.total, "passed": r.passed,
        "failed": r.failed, "blocked": r.blocked, "error": r.error,
        "created_at": r.created_at,
    } for r in items], total, params.page, params.page_size)


@router.get("/runs/{run_id}", summary="查看执行详情", description="查看某次执行的详细状态、统计与时间信息。")
def get_run(
    run_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    run = run_service.get_run(db, project_id, run_id)
    return ok({
        "id": run.id, "project_id": run.project_id, "env_id": run.env_id,
        "suite_id": run.suite_id, "case_ids": run.case_ids, "status": run.status,
        "total": run.total, "passed": run.passed, "failed": run.failed,
        "blocked": run.blocked, "error": run.error, "log_path": run.log_path,
        "started_at": run.started_at, "finished_at": run.finished_at,
        "created_at": run.created_at,
    })


@router.post("/runs/{run_id}/retry", summary="重试失败用例", description="对该批次中失败的用例重新发起执行。")
def retry_run(
    run_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    run = run_service.retry_run(db, project_id, run_id)
    return ok({"run_id": run.id, "status": run.status})


@router.get("/runs/{run_id}/results", summary="查看批次结果", description="列出该批次下所有 UI 用例与接口用例的结果摘要。")
def list_results(
    run_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    from app.models.result import APICaseResult, UICaseResult

    run_service.get_run(db, project_id, run_id)
    ui = db.query(UICaseResult).filter(UICaseResult.run_id == run_id).all()
    api = db.query(APICaseResult).filter(APICaseResult.run_id == run_id).all()
    return ok({
        "ui": [{"id": r.id, "case_id": r.case_id, "status": r.status,
                "llm_comment": r.llm_comment, "duration_ms": r.duration_ms} for r in ui],
        "api": [{"id": r.id, "case_id": r.case_id, "status": r.status,
                 "response_status": r.response_status, "response_time_ms": r.response_time_ms} for r in api],
    })


@router.get("/ui-results/{result_id}", summary="查看 UI 结果", description="查看单条 UI 用例的实际结果、AI 评语与置信度。")
def get_ui_result(result_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    result = evidence_service.get_ui_result(db, result_id)
    return ok({
        "id": result.id, "run_id": result.run_id, "case_id": result.case_id,
        "status": result.status, "actual": result.actual, "llm_comment": result.llm_comment,
        "confidence": float(result.confidence) if result.confidence else None,
        "final_snapshot_path": result.final_snapshot_path,
        "duration_ms": result.duration_ms, "created_at": result.created_at,
    })


@router.get("/ui-results/{result_id}/screenshots", summary="查看步骤截图", description="列出该 UI 结果关联的所有步骤截图记录。")
def list_screenshots(result_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    shots = evidence_service.list_screenshots(db, result_id)
    return ok([{
        "id": s.id, "step_index": s.step_index, "step_desc": s.step_desc,
        "screenshot_path": s.screenshot_path, "is_deleted": s.is_deleted,
    } for s in shots])


@router.get("/screenshots/{screenshot_id}", summary="下载截图", description="下载指定的步骤截图文件。")
def download_screenshot(screenshot_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    from app.core.settings import settings
    from app.models.result import StepScreenshot
    from pathlib import Path

    shot = db.get(StepScreenshot, screenshot_id)
    if not shot:
        raise APIError(404, "截图不存在", 404)
    path = Path(shot.screenshot_path)
    if not path.is_absolute():
        path = settings.screenshot_dir / path
    if not path.exists():
        raise APIError(404, "截图文件不存在", 404)
    return FileResponse(str(path))


@router.delete("/step-screenshots/{screenshot_id}", summary="删除截图", description="删除指定的步骤截图文件与记录。")
def delete_screenshot(
    screenshot_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("test_lead")),
):
    evidence_service.delete_screenshot(db, screenshot_id, user)
    return ok({"deleted": True})


@router.post("/ui-results/{result_id}/screenshots/batch-delete", summary="批量删除截图", description="一次删除该结果下的多张步骤截图。")
def batch_delete_screenshots(
    result_id: int,
    ids: list[int],
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("test_lead")),
):
    count = evidence_service.batch_delete_screenshots(db, result_id, ids, user)
    return ok({"deleted": count})


@router.get("/api-results/{result_id}", summary="查看接口结果", description="查看单条接口用例的请求、响应、断言明细与失败分析。")
def get_api_result(result_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok(evidence_service.api_result_detail(db, result_id))
