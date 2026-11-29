"""执行批次管理。"""
from sqlalchemy.orm import Session

from app.core.response import APIError
from app.models.case import TestCase
from app.models.environment import Environment
from app.models.result import APICaseResult, UICaseResult
from app.models.run import TestRun
from app.models._enums import REVIEW_APPROVED, RESULT_ERROR, RESULT_FAILED
from app.services.requirement_service import safe_dispatch
from app.services.service_common import ensure_project_access, get_or_404
from app.services.suite_service import suite_case_ids


def create_run(db: Session, project_id: int, payload: dict) -> tuple[TestRun, object]:
    from app.tasks.execution_tasks import execute_run

    ensure_project_access(db, project_id)
    env_id = payload.get("env_id")
    if env_id:
        env = get_or_404(db, Environment, env_id, "环境")
        ensure_project_access(db, project_id, env)
    else:
        # 普通用户不必理解“环境”概念：没指定就复用已有环境，没有则自动建一个默认环境
        env = db.query(Environment).filter(Environment.project_id == project_id).order_by(Environment.id).first()
        if not env:
            env = Environment(project_id=project_id, env_name="默认环境", headless=1, timeout=30)
            db.add(env)
            db.flush()

    if payload.get("suite_id"):
        case_ids, _ = suite_case_ids(db, payload["suite_id"])
    else:
        case_ids = payload.get("case_ids") or []
    if not case_ids:
        raise APIError(400, "未选择任何用例")

    cases = db.query(TestCase).filter(TestCase.id.in_(case_ids)).all()
    if len(cases) != len(set(case_ids)):
        raise APIError(400, "部分用例不存在")
    for case in cases:
        ensure_project_access(db, project_id, case)
        if case.review_status != REVIEW_APPROVED:
            raise APIError(400, f"用例「{case.case_name}」尚未评审通过，不可执行")

    run = TestRun(
        project_id=project_id,
        env_id=env.id,
        suite_id=payload.get("suite_id"),
        case_ids=list(dict.fromkeys(case_ids)),
        status="queued",
        total=len(set(case_ids)),
        screenshot_enabled=payload.get("screenshot_enabled", 1),
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    task = safe_dispatch(db, "execute_run", project_id, execute_run, run.id)
    return run, task


def get_run(db: Session, project_id: int, run_id: int) -> TestRun:
    run = get_or_404(db, TestRun, run_id, "执行批次")
    ensure_project_access(db, project_id, run)
    return run


def list_runs(db: Session, project_id: int, page: int = 1, page_size: int = 20):
    ensure_project_access(db, project_id)
    query = db.query(TestRun).filter(TestRun.project_id == project_id)
    total = query.count()
    items = query.order_by(TestRun.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return items, total


def failed_case_ids(db: Session, run_id: int) -> list[int]:
    ui = db.query(UICaseResult.case_id).filter(
        UICaseResult.run_id == run_id, UICaseResult.status.in_((RESULT_FAILED, RESULT_ERROR))
    ).all()
    api = db.query(APICaseResult.case_id).filter(
        APICaseResult.run_id == run_id, APICaseResult.status.in_((RESULT_FAILED, RESULT_ERROR))
    ).all()
    return [r[0] for r in ui] + [r[0] for r in api]


def retry_run(db: Session, project_id: int, run_id: int) -> TestRun:
    old = get_run(db, project_id, run_id)
    case_ids = failed_case_ids(db, old.id)
    if not case_ids:
        raise APIError(400, "该批次没有可重试的失败用例")
    run, _ = create_run(db, project_id, {
        "env_id": old.env_id,
        "case_ids": case_ids,
        "screenshot_enabled": old.screenshot_enabled,
    })
    return run
