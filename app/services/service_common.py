"""服务层通用能力：查询、项目归属校验、版本快照与审计。"""
from typing import Any

from sqlalchemy.orm import Session

from app.core.deps import ensure_project
from app.core.response import APIError
from app.models.user import AuditLog


def get_or_404(db: Session, model, obj_id: int, name: str = "资源"):
    obj = db.get(model, obj_id)
    if not obj:
        raise APIError(404, f"{name}不存在", 404)
    return obj


def ensure_project_access(db: Session, project_id: int, entity: Any = None) -> None:
    ensure_project(db, project_id)
    if entity is not None and getattr(entity, "project_id", project_id) != project_id:
        raise APIError(403, "跨项目访问被拒绝", 403)


def case_snapshot(case) -> dict:
    return {
        "case_name": case.case_name,
        "case_type": case.case_type,
        "exec_engine": case.exec_engine,
        "precondition": case.precondition,
        "steps": case.steps,
        "expected": case.expected,
        "assertions": case.assertions,
        "priority": case.priority,
        "tags": case.tags,
        "source": case.source,
        "depends_case_id": case.depends_case_id,
        "scene_id": case.scene_id,
        "api_info_id": case.api_info_id,
        "requirement_id": case.requirement_id,
        "review_status": case.review_status,
    }


def add_audit(
    db: Session,
    user: dict | None,
    action: str,
    target_type: str,
    target_id: int,
    detail: dict | None = None,
) -> None:
    db.add(AuditLog(
        operator_id=(user or {}).get("id", 0),
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=detail,
    ))
    db.flush()
