"""质量看板接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.response import ok
from app.services import dashboard_service

router = APIRouter(prefix="/api")


@router.get("/projects/{project_id}/dashboard")
def dashboard(
    project_id: int,
    days: int = 30,
    env_id: int | None = None,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    return ok(dashboard_service.get_dashboard(db, project_id, days, env_id))
