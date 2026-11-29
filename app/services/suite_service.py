"""测试套件与编排明细。"""
from sqlalchemy.orm import Session

from app.models.suite import SuiteItem, TestSuite
from app.services.service_common import ensure_project_access, get_or_404


def list_suites(db: Session, project_id: int):
    ensure_project_access(db, project_id)
    return db.query(TestSuite).filter(TestSuite.project_id == project_id).order_by(TestSuite.id.desc()).all()


def create_suite(db: Session, project_id: int, payload: dict) -> TestSuite:
    ensure_project_access(db, project_id)
    suite = TestSuite(
        project_id=project_id,
        name=payload["name"],
        suite_type=payload["suite_type"],
    )
    db.add(suite)
    db.flush()
    for index, item in enumerate(payload.get("items") or []):
        db.add(SuiteItem(
            suite_id=suite.id,
            case_id=item["case_id"],
            sort_order=item.get("sort_order", index),
            depends_case_id=item.get("depends_case_id"),
            failure_policy=item.get("failure_policy", "continue"),
        ))
    db.commit()
    db.refresh(suite)
    return suite


def get_suite(db: Session, project_id: int, suite_id: int) -> TestSuite:
    suite = get_or_404(db, TestSuite, suite_id, "测试套件")
    ensure_project_access(db, project_id, suite)
    return suite


def update_items(db: Session, project_id: int, suite_id: int, items: list[dict]) -> TestSuite:
    suite = get_suite(db, project_id, suite_id)
    db.query(SuiteItem).filter(SuiteItem.suite_id == suite_id).delete()
    for index, item in enumerate(items):
        db.add(SuiteItem(
            suite_id=suite.id,
            case_id=item["case_id"],
            sort_order=item.get("sort_order", index),
            depends_case_id=item.get("depends_case_id"),
            failure_policy=item.get("failure_policy", "continue"),
        ))
    db.commit()
    db.refresh(suite)
    return suite


def suite_case_ids(db: Session, suite_id: int) -> tuple[list[int], dict[int, str]]:
    rows = db.query(SuiteItem).filter(SuiteItem.suite_id == suite_id).order_by(SuiteItem.sort_order).all()
    return [r.case_id for r in rows], {r.case_id: r.failure_policy for r in rows}
