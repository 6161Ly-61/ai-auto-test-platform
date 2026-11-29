"""项目与环境业务服务。"""
from sqlalchemy.orm import Session

from app.core.response import APIError
from app.core.security import encrypt, mask_mapping, validate_target_url
from app.models.environment import Environment
from app.models.project import Project
from app.schemas.project import EnvironmentCreate, EnvironmentUpdate, ProjectCreate, ProjectUpdate
from app.services.service_common import ensure_project_access, get_or_404


def list_projects(db: Session, page: int = 1, page_size: int = 20):
    total = db.query(Project).count()
    items = db.query(Project).order_by(Project.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return items, total


def create_project(db: Session, data: ProjectCreate) -> Project:
    if db.query(Project).filter(Project.name == data.name).first():
        raise APIError(400, "项目名称已存在")
    payload = data.model_dump(exclude_unset=True)
    address_fields = ("web_base_url", "api_base_url", "api_doc_url")
    for url_key in ("web_base_url", "api_base_url"):
        if payload.get(url_key):
            validate_target_url(payload[url_key])
    project = Project(name=data.name, description=data.description)
    db.add(project)
    db.flush()
    # 新手一次填的地址写入默认环境；执行时会自动复用该环境，无需再手动建环境
    env = Environment(project_id=project.id, env_name="默认环境", headless=1, timeout=30)
    env.web_base_url = payload.get("web_base_url")
    env.api_base_url = payload.get("api_base_url")
    if payload.get("api_doc_url"):
        env.remark = f"接口文档地址：{payload['api_doc_url']}"
    db.add(env)
    db.commit()
    db.refresh(project)
    return project


def update_project(db: Session, project_id: int, data: ProjectUpdate) -> Project:
    project = get_or_404(db, Project, project_id, "项目")
    payload = data.model_dump(exclude_unset=True)
    address_fields = ("web_base_url", "api_base_url", "api_doc_url")
    for url_key in ("web_base_url", "api_base_url"):
        if payload.get(url_key):
            validate_target_url(payload[url_key])
    for key, value in payload.items():
        if key not in address_fields:
            setattr(project, key, value)
    # 同步更新默认环境（取最早创建的那条）
    touches_env = any(k in payload for k in address_fields)
    if touches_env:
        env = db.query(Environment).filter(Environment.project_id == project_id).order_by(Environment.id).first()
        if not env:
            env = Environment(project_id=project_id, env_name="默认环境", headless=1, timeout=30)
            db.add(env)
        for key in ("web_base_url", "api_base_url"):
            if key in payload:
                setattr(env, key, payload[key])
        if "api_doc_url" in payload and payload["api_doc_url"]:
            env.remark = f"接口文档地址：{payload['api_doc_url']}"
    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project_id: int) -> None:
    project = get_or_404(db, Project, project_id, "项目")
    from app.models.case import TestCase
    from app.models.run import TestRun

    if db.query(TestCase).filter(TestCase.project_id == project_id).count() or \
            db.query(TestRun).filter(TestRun.project_id == project_id).count():
        raise APIError(400, "存在未归档数据，禁止删除项目")
    db.delete(project)
    db.commit()


def list_environments(db: Session, project_id: int):
    ensure_project_access(db, project_id)
    return db.query(Environment).filter(Environment.project_id == project_id).order_by(Environment.id).all()


def create_environment(db: Session, project_id: int, data: EnvironmentCreate) -> Environment:
    ensure_project_access(db, project_id)
    payload = data.model_dump(exclude_unset=True)
    for url_key in ("web_base_url", "api_base_url"):
        if payload.get(url_key):
            validate_target_url(payload[url_key])
    if payload.get("default_account"):
        payload["default_account"] = encrypt(payload["default_account"])
    env = Environment(project_id=project_id, **payload)
    db.add(env)
    db.commit()
    db.refresh(env)
    return env


def update_environment(db: Session, project_id: int, env_id: int, data: EnvironmentUpdate) -> Environment:
    env = get_or_404(db, Environment, env_id, "环境")
    ensure_project_access(db, project_id, env)
    payload = data.model_dump(exclude_unset=True)
    for url_key in ("web_base_url", "api_base_url"):
        if payload.get(url_key):
            validate_target_url(payload[url_key])
    if payload.get("default_account"):
        payload["default_account"] = encrypt(payload["default_account"])
    for key, value in payload.items():
        setattr(env, key, value)
    db.commit()
    db.refresh(env)
    return env


def check_environment(db: Session, project_id: int, env_id: int) -> dict:
    import time

    import httpx

    env = get_or_404(db, Environment, env_id, "环境")
    ensure_project_access(db, project_id, env)
    result = {}
    for key, url in (("web", env.web_base_url), ("api", env.api_base_url)):
        if not url:
            result[key] = {"reachable": False, "reason": "未配置地址"}
            continue
        started = time.time()
        try:
            resp = httpx.get(url, timeout=env.timeout, verify=bool(env.ssl_verify), follow_redirects=True)
            result[key] = {
                "reachable": resp.status_code < 500,
                "status_code": resp.status_code,
                "elapsed_ms": int((time.time() - started) * 1000),
            }
        except Exception as exc:
            result[key] = {"reachable": False, "reason": str(exc)}
    return result


def environment_out(env: Environment) -> dict:
    data = {
        "id": env.id,
        "project_id": env.project_id,
        "env_name": env.env_name,
        "web_base_url": env.web_base_url,
        "api_base_url": env.api_base_url,
        "headless": env.headless,
        "timeout": env.timeout,
        "ssl_verify": env.ssl_verify,
        "created_at": env.created_at,
    }
    return data
