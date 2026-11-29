"""需求录入、文件解析、场景管理与异步生成任务。"""
import logging
import socket
import threading
from datetime import datetime
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.core.response import APIError
from app.core.settings import settings
from app.models.generation import GenerationTask
from app.models.requirement import Requirement
from app.models.scene import TestScene
from app.services.file_parser import merge_content, parse_attachment
from app.services.service_common import ensure_project_access, get_or_404

logger = logging.getLogger(__name__)


def _broker_available() -> bool:
    """快速探测消息中间件是否可达（仅针对默认的 Redis 配置）。"""
    parsed = urlparse(settings.celery_broker_url)
    if parsed.scheme not in ("redis", "rediss"):
        return True
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 6379
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def _run_task_locally(celery_task, record_id: int, *args) -> None:
    """无 Redis/Celery 时，在后台线程直接执行任务函数，结果仍写入 GenerationTask。"""
    try:
        # 任务的 run 方法已经绑定 self，调用参数与 delay 完全一致
        celery_task.run(*args, record_id)
        logger.info("本地降级任务执行完成：任务 %s", record_id)
    except Exception as exc:
        logger.exception("本地降级任务执行失败：任务 %s", record_id)
        with SessionLocal() as local_db:
            record = local_db.get(GenerationTask, record_id)
            if record and record.status != "success":
                record.status = "failed"
                if not record.error_msg:
                    record.error_msg = f"本地执行失败：{exc}"
                local_db.commit()


def safe_dispatch(db: Session, task_type: str, project_id: int, celery_task, *args) -> GenerationTask:
    """投递任务：优先 Celery，Redis 不可用时自动降级为本地后台执行，不阻塞 API。"""
    record = GenerationTask(project_id=project_id, task_type=task_type, status="queued")
    db.add(record)
    db.flush()
    dispatched = False
    if _broker_available():
        try:
            async_result = celery_task.delay(*args, record.id)
            record.celery_id = async_result.id
            dispatched = True
        except Exception as exc:
            logger.warning("Celery 投递失败，改用本地后台执行：%s", exc)
    else:
        logger.warning("Redis 未启动，任务 %s 改用本地后台执行", record.id)

    if not dispatched:
        threading.Thread(
            target=_run_task_locally,
            args=(celery_task, record.id, *args),
            name=f"local-task-{record.id}",
            daemon=True,
        ).start()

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
