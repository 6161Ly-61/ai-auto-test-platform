"""AI 生成类异步任务。"""
import logging

from sqlalchemy.orm import Session

from app.ai.chains.analysis_chain import analyze_requirement
from app.ai.chains.case_gen_chain import generate_ui_cases as chain_generate_ui_cases
from app.ai.chains.scene_chain import recognize_scene
from app.core.celery_app import celery_app
from app.core.db import SessionLocal
from app.models.case import CaseVersion, TestCase
from app.models.generation import GenerationTask
from app.models.project import Project
from app.models.requirement import Requirement
from app.models.scene import TestScene
from app.models._enums import EXEC_API_RUNNER, EXEC_BROWSER_AGENT, REVIEW_PENDING
from app.services.service_common import case_snapshot

logger = logging.getLogger(__name__)


def _update_task(db: Session, task_id: int | None, status: str, result: dict | None = None, error: str | None = None) -> None:
    if not task_id:
        return
    task = db.get(GenerationTask, task_id)
    if task:
        task.status = status
        if result is not None:
            task.result = result
        if error:
            task.error_msg = error
        db.flush()


def _persist_cases(db: Session, project_id: int, cases, source: str, **extra) -> int:
    count = 0
    for item in cases:
        case = TestCase(
            project_id=project_id,
            case_type="ui",
            exec_engine=EXEC_BROWSER_AGENT,
            case_name=item.case_name,
            precondition=item.precondition,
            steps=[s.model_dump() for s in item.steps],
            expected=item.expected,
            priority=item.priority,
            tags=item.tags,
            source=source,
            review_status=REVIEW_PENDING,
            current_version=1,
            **extra,
        )
        db.add(case)
        db.flush()
        db.add(CaseVersion(case_id=case.id, version=1, snapshot=case_snapshot(case), change_note="AI 生成"))
        count += 1
    return count


@celery_app.task(bind=True, name="app.tasks.generation_tasks.generate_cases")
def generate_cases(self, requirement_id: int, task_id: int | None = None) -> dict:
    db = SessionLocal()
    try:
        req = db.get(Requirement, requirement_id)
        if not req:
            raise ValueError("需求不存在")
        project = db.get(Project, req.project_id)
        analysis = analyze_requirement(project.name, req.merged_content or "")
        generated = chain_generate_ui_cases(project.name, analysis)
        count = _persist_cases(db, project.id, generated.cases, "requirement", requirement_id=req.id)
        req.status = "generated"
        _update_task(db, task_id, "success", {
            "case_count": count,
            "ambiguities": analysis.ambiguities,
        })
        db.commit()
        return {"case_count": count}
    except Exception as exc:
        db.rollback()
        _update_task(db, task_id, "failed", error=str(exc))
        db.commit()
        logger.exception("需求生成用例失败")
        raise
    finally:
        db.close()


@celery_app.task(bind=True, name="app.tasks.generation_tasks.generate_ui_cases")
def generate_ui_cases(self, project_id: int, payload: dict, task_id: int | None = None) -> dict:
    db = SessionLocal()
    try:
        project = db.get(Project, project_id)
        if not project:
            raise ValueError("项目不存在")
        from app.ai.parsers.schemas import RequirementAnalysis

        analysis = RequirementAnalysis(
            module=payload.get("module", "待确认"),
            objective=payload.get("objective", ""),
            business_rules=payload.get("business_rules", []),
            test_points=payload.get("test_points", []),
            ambiguities=payload.get("ambiguities", []),
        )
        generated = chain_generate_ui_cases(project.name, analysis)
        count = _persist_cases(db, project_id, generated.cases, "manual")
        _update_task(db, task_id, "success", {"case_count": count})
        db.commit()
        return {"case_count": count}
    except Exception as exc:
        db.rollback()
        _update_task(db, task_id, "failed", error=str(exc))
        db.commit()
        raise
    finally:
        db.close()


@celery_app.task(bind=True, name="app.tasks.generation_tasks.reanalyze_scene")
def reanalyze_scene(self, scene_id: int, task_id: int | None = None) -> dict:
    db = SessionLocal()
    try:
        scene = db.get(TestScene, scene_id)
        if not scene:
            raise ValueError("场景不存在")
        project = db.get(Project, scene.project_id)
        recognition = recognize_scene(scene.url, scene.page_desc or "", scene.screenshot_path)
        scene.scene_name = recognition.scene_name or scene.scene_name
        scene.page_desc = recognition.visible_text_summary
        scene.status = "success"

        from app.ai.parsers.schemas import RequirementAnalysis

        analysis = RequirementAnalysis(
            module=recognition.scene_name,
            objective=f"验证 {recognition.page_type} 页面",
            test_points=recognition.test_points,
        )
        generated = chain_generate_ui_cases(project.name, analysis)
        count = _persist_cases(db, project.id, generated.cases, "scene", scene_id=scene.id, env_id=scene.env_id)
        _update_task(db, task_id, "success", {"case_count": count, "page_type": recognition.page_type})
        db.commit()
        return {"case_count": count}
    except Exception as exc:
        db.rollback()
        _update_task(db, task_id, "failed", error=str(exc))
        db.commit()
        raise
    finally:
        db.close()
