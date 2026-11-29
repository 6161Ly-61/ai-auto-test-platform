"""验证：新建项目时填入的地址自动写入默认环境，且无需改数据库结构。"""
import pytest

from app.core.db import SessionLocal, init_db
from app.models.environment import Environment
from app.models.project import Project
from app.schemas.project import ProjectCreate
from app.services.project_service import create_project, list_environments


def test_create_project_seeds_default_environment():
    init_db()
    db = SessionLocal()
    name = "地址验证项目"
    old = db.query(Project).filter(Project.name == name).first()
    if old:
        db.query(Environment).filter(Environment.project_id == old.id).delete(synchronize_session=False)
        db.delete(old)
    db.commit()

    project = create_project(db, ProjectCreate(
        name=name,
        web_base_url="https://demo.com",
        api_base_url="https://api.demo.com",
        api_doc_url="https://demo.com/docs",
    ))
    envs = list_environments(db, project.id)
    assert len(envs) == 1
    env = envs[0]
    assert env.env_name == "默认环境"
    assert env.web_base_url == "https://demo.com"
    assert env.api_base_url == "https://api.demo.com"
    assert "接口文档地址" in (env.remark or "")

    db.query(Environment).filter(Environment.project_id == project.id).delete(synchronize_session=False)
    db.query(Project).filter(Project.id == project.id).delete(synchronize_session=False)
    db.commit()
    db.close()


def test_invalid_domain_is_rejected():
    init_db()
    db = SessionLocal()
    from app.core.response import APIError
    from app.models.project import Project
    name = "拦截验证项目"
    db.query(Project).filter(Project.name == name).delete(synchronize_session=False)
    db.commit()
    with pytest.raises(APIError):
        create_project(db, ProjectCreate(name=name, web_base_url="https://not-allowed.example.org"))
    assert db.query(Project).filter(Project.name == name).count() == 0
    db.close()
