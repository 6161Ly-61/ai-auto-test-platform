"""项目与环境接口。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import ensure_project, get_current_user, require_role
from app.core.response import page, ok
from app.models.environment import Environment
from app.schemas.common import PageParams
from app.schemas.project import EnvironmentCreate, EnvironmentUpdate, ProjectCreate, ProjectUpdate
from app.services import project_service

router = APIRouter(prefix="/api", tags=["项目与环境"])


@router.get("/projects", summary="查看项目列表", description="分页查询项目列表，可指定页码和每页条数。")
def list_projects(params: PageParams = Depends(), db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    items, total = project_service.list_projects(db, params.page, params.page_size)
    rows = []
    for p in items:
        env = db.query(Environment).filter(Environment.project_id == p.id).order_by(Environment.id).first()
        doc_url = ""
        if env and env.remark and env.remark.startswith("接口文档地址："):
            doc_url = env.remark.split("：", 1)[1]
        rows.append({
            "id": p.id, "name": p.name, "description": p.description,
            "status": p.status, "created_at": p.created_at, "updated_at": p.updated_at,
            "web_base_url": (env.web_base_url if env else None) or "",
            "api_base_url": (env.api_base_url if env else None) or "",
            "api_doc_url": doc_url,
        })
    return page(rows, total, params.page, params.page_size)


@router.post("/projects", summary="新建项目", description="创建一个新的测试项目。需测试负责人及以上角色。")
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    user: dict = Depends(require_role("test_lead")),
):
    project = project_service.create_project(db, payload)
    return ok({"id": project.id, "name": project.name, "status": project.status})


@router.put("/projects/{project_id}", summary="修改项目", description="修改指定项目的名称、描述和状态。")
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    project = project_service.update_project(db, project_id, payload)
    return ok({"id": project.id, "name": project.name, "status": project.status})


@router.delete("/projects/{project_id}", summary="删除项目", description="删除指定项目；项目内存在未归档数据时不可删除。仅管理员可用。")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("admin")),
):
    project_service.delete_project(db, project_id)
    return ok({"deleted": True})


@router.get("/projects/{project_id}/envs", summary="查看环境列表", description="列出该项目下配置的所有测试环境。")
def list_envs(project_id: int, db: Session = Depends(get_db), _: dict = Depends(get_current_user)):
    return ok([project_service.environment_out(e) for e in project_service.list_environments(db, project_id)])


@router.post("/projects/{project_id}/envs", summary="新建环境", description="为项目新增一个测试环境，如测试服、预发布环境。")
def create_env(
    project_id: int,
    payload: EnvironmentCreate,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    env = project_service.create_environment(db, project_id, payload)
    return ok(project_service.environment_out(env))


@router.put("/envs/{env_id}", summary="修改环境", description="修改指定环境的地址、变量等配置。")
def update_env(
    env_id: int,
    payload: EnvironmentUpdate,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(require_role("test_lead")),
):
    env = project_service.update_environment(db, project_id, env_id, payload)
    return ok(project_service.environment_out(env))


@router.post("/envs/{env_id}/check", summary="检测环境连通性", description="检查环境地址是否可访问，用于执行前的可用性确认。")
def check_env(
    env_id: int,
    project_id: int,
    db: Session = Depends(get_db),
    _: dict = Depends(get_current_user),
):
    return ok(project_service.check_environment(db, project_id, env_id))
