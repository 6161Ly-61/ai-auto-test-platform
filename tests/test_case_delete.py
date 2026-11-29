"""用例删除功能回归测试。"""
import uuid

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _auth():
    from app.core.db import init_db
    from app.core.db import SessionLocal
    from app.services.user_service import ensure_default_admin

    init_db()
    with SessionLocal() as db:
        ensure_default_admin(db)
    login = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    return {"Authorization": f"Bearer {login.json()['data']['access_token']}"}


def _make_case(db, project_id, name):
    from app.schemas.case import CaseCreate
    from app.services import case_service

    return case_service.create_case(db, project_id, CaseCreate(
        case_name=name, case_type="ui", expected="应成功", priority="P2",
    ))


def _make_project(headers, name):
    created = client.post("/api/projects", json={"name": f"{name}-{uuid.uuid4().hex[:6]}"}, headers=headers)
    assert created.status_code == 200
    return created.json()["data"]["id"]


def test_delete_case_removes_related_data():
    headers = _auth()
    pid = _make_project(headers, "删除用例项目")

    from app.core.db import SessionLocal
    from app.models.case import CaseReview, CaseVersion, TestCase
    from app.models.suite import SuiteItem, TestSuite

    with SessionLocal() as db:
        case = _make_case(db, pid, "待删除用例")
        case_id = case.id
        db.add(CaseVersion(case_id=case_id, version=1, snapshot={"case_name": "待删除用例"}))
        db.add(CaseReview(case_id=case_id, reviewer="admin", decision="approved"))
        suite = TestSuite(project_id=pid, name="删除测试套件", suite_type="functional")
        db.add(suite)
        db.flush()
        db.add(SuiteItem(suite_id=suite.id, case_id=case_id, sort_order=1))
        db.commit()

    resp = client.delete(f"/api/cases/{case_id}?project_id={pid}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["code"] == 0

    with SessionLocal() as db:
        assert db.query(TestCase).filter(TestCase.id == case_id).count() == 0
        assert db.query(CaseVersion).filter(CaseVersion.case_id == case_id).count() == 0
        assert db.query(CaseReview).filter(CaseReview.case_id == case_id).count() == 0
        assert db.query(SuiteItem).filter(SuiteItem.case_id == case_id).count() == 0


def test_delete_case_blocked_when_results_exist():
    headers = _auth()
    pid = _make_project(headers, "删除拦截项目")

    from app.core.db import SessionLocal
    from app.models.case import TestCase
    from app.models.result import APICaseResult

    with SessionLocal() as db:
        case = _make_case(db, pid, "已执行用例")
        case_id = case.id
        db.add(APICaseResult(run_id=1, case_id=case_id, status="passed", request_url="https://demo.com/x"))
        db.commit()

    resp = client.delete(f"/api/cases/{case_id}?project_id={pid}", headers=headers)
    assert resp.status_code == 400
    assert "执行记录" in resp.json()["message"]

    with SessionLocal() as db:
        assert db.query(TestCase).filter(TestCase.id == case_id).count() == 1


def test_delete_case_not_found():
    headers = _auth()
    pid = _make_project(headers, "删除不存在用例项目")
    resp = client.delete(f"/api/cases/999999?project_id={pid}", headers=headers)
    assert resp.status_code == 404
