"""Celery 实例与任务注册。"""
from celery import Celery

from app.core.settings import settings

celery_app = Celery(
    "ai-auto-test-platform",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.tasks.execution_tasks",
        "app.tasks.generation_tasks",
        "app.tasks.report_tasks",
    ],
)

celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_track_started=True,
    result_expires=86400,
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_routes={
        "app.tasks.execution_tasks.*": {"queue": "execution"},
        "app.tasks.generation_tasks.*": {"queue": "generation"},
        "app.tasks.report_tasks.*": {"queue": "report"},
    },
)
