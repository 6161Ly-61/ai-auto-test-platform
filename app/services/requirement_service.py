"""需求录入、文件解析、场景管理与异步生成任务。"""
import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.response import APIError
from app.core.settings import settings
from app.models.generation import GenerationTask
from app.models.requirement import Requirement
from app.models.scene import TestScene
from app.services.file_parser import merge_content, parse_attachment
from app.services.service_common import ensure_project_access, get_or_404

logger = logging.getLogger(__name__)


def safe_dispatch(db: Session, task_type: str, project_id: int, celery_task, *args) -> GenerationTask:
    """投递 Celery 任务；Broker 不可用时记录失败状态，不阻塞 API。"""
    record = GenerationTask(project_id=project_id, task_type=task_type, status="queued")
    db.add(record)
    db.flush()
    try:
        async_result = celery_task.delay(*args, record.id)
        record.celery_id = async_result.id
    except Exception as exc:
        record.status = "failed"
        record.error_msg = f"任务投递失败（请检查 Redis/Celery）：{exc}"
        logger.warning("Celery 投递失败: %s", exc)
    db.commit()
    db.refresh(record)
    return record


def create_requirement(
    db: Session,
    project_id: int,
    text_content: str | None,
    uploads: list,
) -> Requirement:
    ensure_project_access(db, project_id)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    parsed = []
    for upload in uploads:
        content = upload.file.read()
        filename = upload.filename or "unnamed"
        path = settings.upload_dir / f"{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{filename}"
        path.write_bytes(content)
        parsed.append(parse_attachment(filename, str(path), content))

    input_type = "text" if not uploads else ("mixed" if text_content else "file")
    if not text_content and not parsed:
        raise APIError(400, "文本内容与附件不能同时为空")

    req = Requirement(
        project_id=project_id,
        text_content=text_content,
        input_type=input_type,
        attachments=[
            {"filename": p.filename, "path": p.path, "type": p.content_type,
             "status": p.status, "summary": p.summary}
            for p in parsed
        ],
        merged_content=merge_content(text_content, parsed),
        status="pending",
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


def get_requirement(db: Session, project_id: int, req_id: int) -> Requirement:
    req = get_or_404(db, Requirement, req_id, "需求")
    ensure_project_access(db, project_id, req)
    return req


def create_scene(db: Session, project_id: int, env_id: int | None, url: str, name: str | None) -> TestScene:
    from app.core.security import validate_target_url

    validate_target_url(url)
    ensure_project_access(db, project_id)
    scene = TestScene(
        project_id=project_id,
        env_id=env_id,
        url=url,
        scene_name=name or urlparse_name(url),
        status="pending",
    )
    db.add(scene)
    db.commit()
    db.refresh(scene)
    return scene


def urlparse_name(url: str) -> str:
    from urllib.parse import urlparse

    return urlparse(url).path.strip("/").split("/")[-1][:80] or "页面场景"
