"""FastAPI 入口：路由注册、异常处理与启动初始化。"""
import logging

from fastapi import FastAPI

from app.core.response import register_exception_handlers
from app.core.settings import settings
from app.routers import (
    apis, auth, cases, dashboard, defects, projects,
    reports, requirements, runs, suites, system,
)

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

app = FastAPI(
    title="AI 自动化测试平台",
    version="1.0.0",
    description="Web UI 测试与 HTTP 接口测试统一管理平台",
)

register_exception_handlers(app)

for module in (
    auth, projects, requirements, apis, cases, suites,
    runs, defects, reports, dashboard, system,
):
    app.include_router(module.router)


@app.on_event("startup")
def startup() -> None:
    from app.core.db import init_db
    from app.services.user_service import ensure_default_admin
    from app.core.db import SessionLocal

    settings.ensure_dirs()
    init_db()
    with SessionLocal() as db:
        ensure_default_admin(db)


@app.get("/health", tags=["系统状态"], summary="健康检查", description="返回平台运行状态，用于监控与探活。")
def health() -> dict:
    return {"code": 0, "message": "ok", "data": {"status": "up"}}
