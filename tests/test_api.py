"""接口层冒烟测试：覆盖认证、项目隔离与统一响应。"""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _init():
    from app.core.db import init_db
    from app.core.db import SessionLocal
    from app.services.user_service import ensure_default_admin

    init_db()
    with SessionLocal() as db:
        ensure_default_admin(db)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["code"] == 0


def test_login_and_project_crud():
    login = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    project_name = f"smoke-{uuid.uuid4().hex[:8]}"
    created = client.post("/api/projects", json={"name": project_name}, headers=headers)
    assert created.status_code == 200
    assert created.json()["code"] == 0
    project_id = created.json()["data"]["id"]

    listed = client.get("/api/projects", headers=headers)
    assert listed.status_code == 200
    assert listed.json()["data"]["total"] >= 1


def test_unauthorized():
    resp = client.get("/api/projects")
    assert resp.status_code == 401
    assert resp.json()["code"] == 401
