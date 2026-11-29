"""接口集合、接口定义、OpenAPI 导入与单条调试。"""
import json
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.response import APIError
from app.core.security import mask_mapping, validate_target_url
from app.executors.variable_pool import render
from app.models.api import ApiCollection, ApiInfo
from app.models.case import TestCase
from app.models._enums import EXEC_API_RUNNER
from app.services.service_common import ensure_project_access, get_or_404


def list_collections(db: Session, project_id: int):
    ensure_project_access(db, project_id)
    return db.query(ApiCollection).filter(ApiCollection.project_id == project_id).order_by(ApiCollection.id).all()


def create_collection(db: Session, project_id: int, name: str, description: str | None, source: str = "manual") -> ApiCollection:
    ensure_project_access(db, project_id)
    collection = ApiCollection(
        project_id=project_id, name=name, description=description, source=source, status="success"
    )
    db.add(collection)
    db.commit()
    db.refresh(collection)
    return collection


def create_api(db: Session, project_id: int, collection_id: int, payload: dict) -> ApiInfo:
    collection = get_or_404(db, ApiCollection, collection_id, "接口集合")
    ensure_project_access(db, project_id, collection)
    api = ApiInfo(collection_id=collection_id, **payload)
    db.add(api)
    db.commit()
    db.refresh(api)
    return api


def import_openapi(db: Session, project_id: int, payload: dict) -> tuple[ApiCollection, int]:
    """解析 OpenAPI 3 / Swagger 2（JSON 或 YAML）生成集合、接口与基础用例。"""
    import yaml

    ensure_project_access(db, project_id)
    content = payload.get("content")
    if payload.get("source") == "openapi_url":
        url = validate_target_url(payload.get("location", ""))
        resp = httpx.get(url, timeout=20)
        resp.raise_for_status()
        content = resp.text
    if not content:
        raise APIError(400, "缺少接口文档内容")

    try:
        spec = json.loads(content)
    except json.JSONDecodeError:
        spec = yaml.safe_load(content)
    if not isinstance(spec, dict) or "paths" not in spec:
        raise APIError(400, "不是有效的 OpenAPI 文档")

    collection = create_collection(
        db, project_id,
        payload.get("collection_name") or spec.get("info", {}).get("title", "导入集合")[:100],
        spec.get("info", {}).get("description"),
        source="openapi",
    )
    count = 0
    for path, methods in (spec.get("paths") or {}).items():
        for method, operation in methods.items():
            if method.lower() not in {"get", "post", "put", "delete", "patch"}:
                continue
            api = ApiInfo(
                collection_id=collection.id,
                name=operation.get("summary") or f"{method.upper()} {path}",
                method=method.upper(),
                path=path,
                headers={"Content-Type": "application/json"},
                query_params={},
                body_type="json" if operation.get("requestBody") else "none",
                body_content="{}",
                extractors=[],
            )
            db.add(api)
            db.flush()
            success_code = 200
            for code in operation.get("responses", {}):
                if str(code).startswith("2"):
                    success_code = int(code)
                    break
            db.add(TestCase(
                project_id=project_id,
                case_type="api",
                exec_engine=EXEC_API_RUNNER,
                api_info_id=api.id,
                case_name=f"[正向] {api.name}",
                expected=f"响应状态码 {success_code}",
                assertions=[{"type": "status_code", "expect": success_code}],
                priority="P1",
                tags=["冒烟", "正向"],
                source="api_doc",
                review_status="pending",
                current_version=1,
            ))
            count += 1
    db.commit()
    return collection, count


def debug_api(db: Session, project_id: int, payload: dict) -> dict:
    """单条接口调试：发送真实请求并返回渲染后的报文，不写入正式结果。"""
    api_id = payload.get("api_id")
    env_vars = payload.get("env_vars") or {}
    if api_id:
        api = get_or_404(db, ApiInfo, api_id, "接口定义")
        collection = get_or_404(db, ApiCollection, api.collection_id, "接口集合")
        ensure_project_access(db, project_id, collection)
        method = api.method
        url = render(api.path, env_vars)
        headers = render(api.headers or {}, env_vars)
        body = render(api.body_content or "", env_vars)
        query = render(api.query_params or {}, env_vars)
        base = payload.get("base_url", "")
    else:
        method = payload.get("method", "GET").upper()
        url = payload.get("url", "")
        headers = payload.get("headers") or {}
        body = payload.get("body", "")
        query = payload.get("query_params") or {}
        base = payload.get("base_url", "")
    full_url = base.rstrip("/") + "/" + url.lstrip("/") if base else url
    validate_target_url(full_url)
    started = __import__("time").time()
    try:
        resp = httpx.request(
            method, full_url, headers=headers, params=query,
            content=body.encode() if isinstance(body, str) and body else None,
            timeout=payload.get("timeout", 15),
            verify=bool(payload.get("ssl_verify", True)),
            follow_redirects=True,
        )
        result = {
            "request_url": str(resp.request.url),
            "request_headers": mask_mapping(dict(resp.request.headers)),
            "request_body": body,
            "response_status": resp.status_code,
            "response_body": resp.text[:64 * 1024],
            "elapsed_ms": int((__import__("time").time() - started) * 1000),
        }
    except Exception as exc:
        raise APIError(500, f"接口调试失败：{exc}", 500)
    return result
