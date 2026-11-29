"""项目与环境接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import ensure_project, get_current_user, require_role
from app.core.response import page, ok
from app.schemas.common import PageParams
from app.schemas.project import EnvironmentCreate, EnvironmentUpdate, ProjectCreate, ProjectUpdate
from app.services import project_service

router = APIRouter(prefix="/api")


@router.get("/projects")
def list_projects(params: PageParams = Depends(), db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    items, total = project_service.list_projects(db, params.page, params.page_size)
    return page([{
        "id": p.id, "name": p.name, "description": p.description,
        "status": p.status, "created_at": p.created_at, "updated_at": p.updated_at,
    } for p in items], total, params.page, params.page_size)


@router.post("/projects")
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("test_lead")),
):
    project = project_service.create_project(db, payload)
    return ok({"id": project.id, "name": project.name, "status": project.status})


@router.put("/projects/{project_id}")
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    project = project_service.update_project(db, project_id, payload)
    return ok({"id": project.id, "name": project.name, "status": project.status})


@router.delete("/projects/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    project_service.delete_project(db, project_id)
    return ok({"deleted": True})


@router.get("/projects/{project_id}/envs")
def list_envs(project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok([project_service.environment_out(e) for e in project_service.list_environments(db, project_id)])


@router.post("/projects/{project_id}/envs")
def create_env(
    project_id: int,
    payload: EnvironmentCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    env = project_service.create_environment(db, project_id, payload)
    return ok(project_service.environment_out(env))


@router.put("/envs/{env_id}")
def update_env(
    env_id: int,
    payload: EnvironmentUpdate,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    env = project_service.update_environment(db, project_id, env_id, payload)
    return ok(project_service.environment_out(env))


@router.post("/envs/{env_id}/check")
def check_env(
    env_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    return ok(project_service.check_environment(db, project_id, env_id))
