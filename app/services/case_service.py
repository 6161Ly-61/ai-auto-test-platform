"""用例管理：版本快照、评审与回滚。"""
from sqlalchemy.orm import Session

from app.core.response import APIError
from app.models.case import CaseReview, CaseVersion, TestCase
from app.models._enums import EXEC_API_RUNNER, EXEC_BROWSER_AGENT, REVIEW_APPROVED, REVIEW_REJECTED
from app.schemas.case import CaseCreate, CaseReviewRequest, CaseUpdate
from app.services.service_common import case_snapshot, ensure_project_access, get_or_404


def list_cases(
    db: Session,
    project_id: int,
    case_type: str | None = None,
    review_status: str | None = None,
    tag: str | None = None,
    page: int = 1,
    page_size: int = 20,
):
    ensure_project_access(db, project_id)
    query = db.query(TestCase).filter(TestCase.project_id == project_id)
    if case_type:
        query = query.filter(TestCase.case_type == case_type)
    if review_status:
        query = query.filter(TestCase.review_status == review_status)
    total = query.count()
    items = query.order_by(TestCase.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    if tag:
        items = [c for c in items if tag in (c.tags or [])]
    return items, total


def create_case(db: Session, project_id: int, data: CaseCreate) -> TestCase:
    ensure_project_access(db, project_id)
    engine = EXEC_API_RUNNER if data.case_type == "api" else EXEC_BROWSER_AGENT
    if data.case_type == "api" and not data.assertions:
        raise APIError(400, "接口用例必须配置断言")
    case = TestCase(
        project_id=project_id,
        case_type=data.case_type,
        exec_engine=engine,
        case_name=data.case_name,
        precondition=data.precondition,
        steps=data.steps,
        expected=data.expected,
        assertions=data.assertions,
        priority=data.priority,
        tags=data.tags or [],
        source=data.source,
        scene_id=data.scene_id,
        api_info_id=data.api_info_id,
        requirement_id=data.requirement_id,
        depends_case_id=data.depends_case_id,
        review_status="pending",
        current_version=1,
    )
    db.add(case)
    db.flush()
    db.add(CaseVersion(case_id=case.id, version=1, snapshot=case_snapshot(case), change_note="创建用例"))
    db.commit()
    db.refresh(case)
    return case


def update_case(db: Session, project_id: int, case_id: int, data: CaseUpdate) -> TestCase:
    case = get_or_404(db, TestCase, case_id, "用例")
    ensure_project_access(db, project_id, case)
    payload = data.model_dump(exclude_unset=True)
    note = payload.pop("change_note", "编辑用例")
    for key, value in payload.items():
        setattr(case, key, value)
    case.current_version += 1
    db.add(CaseVersion(case_id=case.id, version=case.current_version, snapshot=case_snapshot(case), change_note=note))
    db.commit()
    db.refresh(case)
    return case


def review_case(db: Session, project_id: int, case_id: int, data: CaseReviewRequest, reviewer: str) -> TestCase:
    case = get_or_404(db, TestCase, case_id, "用例")
    ensure_project_access(db, project_id, case)
    if data.decision == REVIEW_REJECTED and not data.comment:
        raise APIError(400, "驳回必须填写理由")
    case.review_status = data.decision
    db.add(CaseReview(case_id=case.id, reviewer=reviewer, decision=data.decision, comment=data.comment))
    db.commit()
    db.refresh(case)
    return case


def rollback_case(db: Session, project_id: int, case_id: int, version: int) -> TestCase:
    case = get_or_404(db, TestCase, case_id, "用例")
    ensure_project_access(db, project_id, case)
    snapshot = db.query(CaseVersion).filter(
        CaseVersion.case_id == case_id, CaseVersion.version == version
    ).first()
    if not snapshot:
        raise APIError(404, "目标版本不存在", 404)
    for key, value in snapshot.snapshot.items():
        if hasattr(case, key):
            setattr(case, key, value)
    case.current_version = case.current_version + 1
    db.add(CaseVersion(
        case_id=case.id,
        version=case.current_version,
        snapshot=case_snapshot(case),
        change_note=f"回滚至版本 {version}",
    ))
    db.commit()
    db.refresh(case)
    return case


def list_versions(db: Session, project_id: int, case_id: int):
    case = get_or_404(db, TestCase, case_id, "用例")
    ensure_project_access(db, project_id, case)
    return db.query(CaseVersion).filter(CaseVersion.case_id == case_id).order_by(CaseVersion.version).all()


def delete_case(db: Session, project_id: int, case_id: int) -> None:
    """删除用例及其历史版本、评审记录、套件归属。

    已有执行结果的用例不允许删除，以免测试报告数据残缺。
    """
    case = db.query(TestCase).filter(TestCase.id == case_id, TestCase.project_id == project_id).first()
    if not case:
        raise APIError(404, "用例不存在", 404)
    ensure_project_access(db, project_id, case)

    from app.models.result import APICaseResult, UICaseResult
    from app.models.suite import SuiteItem

    if db.query(UICaseResult).filter(UICaseResult.case_id == case_id).count() or \
            db.query(APICaseResult).filter(APICaseResult.case_id == case_id).count():
        raise APIError(400, "该用例已有执行记录，为保留测试报告数据暂不可删除")

    db.query(CaseVersion).filter(CaseVersion.case_id == case_id).delete(synchronize_session=False)
    db.query(CaseReview).filter(CaseReview.case_id == case_id).delete(synchronize_session=False)
    db.query(SuiteItem).filter(SuiteItem.case_id == case_id).delete(synchronize_session=False)
    db.delete(case)
    db.commit()
