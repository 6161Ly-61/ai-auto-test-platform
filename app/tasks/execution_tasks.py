"""执行调度 Celery 任务：失败隔离、依赖阻塞与证据落库。"""
import logging
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy.orm import Session

from app.core.celery_app import celery_app
from app.core.db import SessionLocal
from app.executors.api_runner import execute_api_case
from app.executors.ui_runner import execute_ui_case
from app.models.api import ApiInfo
from app.models.case import TestCase
from app.models.environment import Environment
from app.models.result import APICaseResult, StepScreenshot, UICaseResult
from app.models.run import TestRun
from app.models._enums import (
    BLOCKING_RESULTS, RESULT_BLOCKED, RESULT_PASSED, RUN_FAILED, RUN_PARTIAL, RUN_RUNNING, RUN_SUCCESS,
)

logger = logging.getLogger(__name__)


def _write_ui_result(
    db: Session, run: TestRun, case: TestCase, result, batch_vars: dict
) -> None:
    from app.core.settings import settings

    ui_result = UICaseResult(
        run_id=run.id,
        case_id=case.id,
        case_version=case.current_version,
        env_snapshot={"env_id": run.env_id, "variables": batch_vars},
        status=result.status,
        actual=result.actual[:60000] if result.actual else "",
        llm_comment=result.llm_comment,
        confidence=result.confidence,
        final_snapshot_path=result.final_snapshot_path,
        duration_ms=result.duration_ms,
    )
    db.add(ui_result)
    db.flush()

    for shot in result.screenshots:
        path = Path(shot["path"])
        if not path.is_absolute():
            path = settings.screenshot_dir / path
        deleted = 0
        if result.status == RESULT_PASSED:
            try:
                path.unlink(missing_ok=True)
                deleted = 1
            except OSError:
                logger.warning("截图清理失败：%s", path)
        db.add(StepScreenshot(
            ui_result_id=ui_result.id,
            step_index=shot.get("step_index", 0),
            step_desc=shot.get("step_desc", ""),
            screenshot_path=str(path),
            is_deleted=deleted,
        ))


def _write_api_result(db: Session, run: TestRun, case: TestCase, result) -> None:
    db.add(APICaseResult(
        run_id=run.id,
        case_id=case.id,
        case_version=case.current_version,
        status=result.status,
        request_url=result.request_url,
        request_headers=result.request_headers,
        request_body=result.request_body,
        response_status=result.response_status,
        response_body=result.response_body,
        response_time_ms=result.response_time_ms,
        assertion_detail=result.assertion_detail,
        error_msg=result.error_msg,
    ))


@celery_app.task(bind=True, name="app.tasks.execution_tasks.execute_run")
def execute_run(self, run_id: int, task_id: int | None = None) -> dict:
    db = SessionLocal()
    try:
        run = db.get(TestRun, run_id)
        if not run:
            raise ValueError("执行批次不存在")
        env = db.get(Environment, run.env_id)
        if not env:
            raise ValueError("执行环境不存在")

        run.status = RUN_RUNNING
        run.started_at = datetime.utcnow()
        db.commit()

        result_status: dict[int, str] = {}
        batch_vars: dict = {}
        counters = {"passed": 0, "failed": 0, "blocked": 0, "error": 0}

        for case_id in run.case_ids:
            case = db.get(TestCase, case_id)
            if not case:
                continue
            depends = result_status.get(case.depends_case_id) if case.depends_case_id else None
            if depends in BLOCKING_RESULTS:
                status = RESULT_BLOCKED
                if case.case_type == "api":
                    _write_api_result(db, run, case, SimpleNamespace(
                        status=status, request_url="", request_headers={},
                        request_body="", response_status=None, response_body="",
                        response_time_ms=0, assertion_detail=[],
                        error_msg=f"前置用例 {case.depends_case_id} 未通过",
                    ))
                else:
                    _write_ui_result(db, run, case, SimpleNamespace(
                        status=status, actual="", llm_comment=f"前置用例 {case.depends_case_id} 未通过",
                        confidence=None, final_snapshot_path=None,
                        screenshots=[], duration_ms=0,
                    ), batch_vars)
                result_status[case.id] = status
                counters["blocked"] += 1
                continue

            try:
                if case.case_type == "api":
                    api = db.get(ApiInfo, case.api_info_id) if case.api_info_id else None
                    if not api:
                        raise ValueError("用例未关联接口定义")
                    api_result = execute_api_case(
                        db, api, case.expected or "", case.assertions or [], env, batch_vars, run.id
                    )
                    _write_api_result(db, run, case, api_result)
                    status = api_result.status
                else:
                    ui_result = execute_ui_case(
                        case, env, batch_vars, run.id, run.project_id,
                        screenshot_enabled=bool(run.screenshot_enabled),
                    )
                    _write_ui_result(db, run, case, ui_result, batch_vars)
                    status = ui_result.status
                result_status[case.id] = status
                counters[status] = counters.get(status, 0) + 1
            except Exception as exc:
                logger.exception("用例执行异常 case=%s", case.id)
                error_result = SimpleNamespace(
                    status="error", request_url="", request_headers={}, request_body="",
                    response_status=None, response_body="", response_time_ms=0,
                    assertion_detail=[], error_msg=str(exc),
                    actual=str(exc), llm_comment=str(exc), confidence=None,
                    final_snapshot_path=None, screenshots=[], duration_ms=0,
                )
                if case.case_type == "api":
                    _write_api_result(db, run, case, error_result)
                else:
                    _write_ui_result(db, run, case, error_result, batch_vars)
                result_status[case.id] = "error"
                counters["error"] += 1
            db.commit()

        run.passed, run.failed = counters["passed"], counters["failed"]
        run.blocked, run.error = counters["blocked"], counters["error"]
        run.status = (
            RUN_SUCCESS if counters["failed"] == 0 and counters["error"] == 0 and counters["blocked"] == 0
            else RUN_PARTIAL if counters["passed"] > 0
            else RUN_FAILED
        )
        run.finished_at = datetime.utcnow()
        db.commit()

        # 执行完成自动生成报告，用户无需再手动填写报告参数
        report_id = None
        try:
            from app.tasks.generation_tasks import _update_task

            _update_task(db, task_id, "success", {
                "run_id": run_id, "status": run.status, **counters,
            })
        except Exception:
            logger.exception("回写执行任务状态失败 task=%s", task_id)
        try:
            from app.services.report_service import create_report

            report = create_report(db, run.project_id, {
                "report_name": f"执行报告 #{run_id}",
                "scope_type": "selected_runs",
                "scope_ids": [run_id],
                "export_formats": ["docx", "md", "html"],
            })
            report_id = report.id
        except Exception:
            logger.exception("执行后自动生成报告失败 run=%s", run_id)

        return {"run_id": run_id, "status": run.status, "report_id": report_id, **counters}
    except Exception as exc:
        db.rollback()
        logger.exception("批次执行失败 run=%s", run_id)
        run = db.get(TestRun, run_id)
        if run:
            run.status = RUN_FAILED
            run.finished_at = datetime.utcnow()
            db.commit()
            try:
                from app.tasks.generation_tasks import _update_task

                _update_task(db, task_id, "failed", error=str(exc))
            except Exception:
                logger.exception("回写执行任务失败状态异常 task=%s", task_id)
            try:
                from app.services.report_service import create_report

                create_report(db, run.project_id, {
                    "report_name": f"执行报告 #{run_id}（异常终止）",
                    "scope_type": "selected_runs",
                    "scope_ids": [run_id],
                    "export_formats": ["docx", "md", "html"],
                })
            except Exception:
                logger.exception("异常批次自动生成报告失败 run=%s", run_id)
        raise
    finally:
        db.close()
