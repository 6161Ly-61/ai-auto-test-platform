"""HTTP 接口执行器：变量渲染、重试、断言与响应提取。"""
import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.core.security import decrypt, mask_mapping, mask_text
from app.core.settings import settings
from app.executors.assertion_engine import all_passed, run_assertions
from app.executors.variable_pool import apply_extractors, merge_variables, render
from app.models.api import ApiInfo
from app.models._enums import RESULT_ERROR, RESULT_FAILED, RESULT_PASSED


@dataclass
class ApiExecutionResult:
    status: str
    request_url: str = ""
    request_headers: dict = field(default_factory=dict)
    request_body: str = ""
    response_status: int | None = None
    response_body: str = ""
    response_time_ms: int = 0
    assertion_detail: list = field(default_factory=list)
    error_msg: str | None = None
    variables: dict = field(default_factory=dict)


def _parse_body(text: str) -> Any:
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        return text


def execute_api_case(
    db: Session,
    api_info: ApiInfo,
    expected: str,
    assertions: list[dict] | None,
    env,
    batch_vars: dict,
    run_id: int = 0,
) -> ApiExecutionResult:
    variables = merge_variables(env.env_vars, batch_vars)
    if env.default_account:
        account = decrypt(env.default_account) or {}
        variables.setdefault("username", account.get("username", ""))
        variables.setdefault("password", account.get("password", ""))
        variables.setdefault("token", account.get("token", ""))

    path = render(api_info.path, variables)
    base = (env.api_base_url or "").rstrip("/")
    url = path if path.startswith("http") else base + "/" + path.lstrip("/")
    headers = render(env.extra_headers or {}, variables)
    headers.update(render(api_info.headers or {}, variables))
    params = render(api_info.query_params or {}, variables)
    body = render(api_info.body_content or "", variables)

    limit = settings.max_response_kb * 1024
    max_retries = 2
    last_error: Exception | None = None
    started = time.time()
    for attempt in range(max_retries + 1):
        try:
            response = httpx.request(
                api_info.method, url, headers=headers, params=params,
                content=body.encode("utf-8") if body else None,
                timeout=httpx.Timeout(15.0, connect=5.0),
                verify=bool(env.ssl_verify),
                follow_redirects=True,
                proxies=env.proxy or None,
            )
            last_error = None
            break
        except Exception as exc:
            last_error = exc
            if attempt >= max_retries:
                return ApiExecutionResult(
                    status=RESULT_ERROR,
                    request_url=url,
                    request_headers=mask_mapping(headers),
                    request_body=mask_text(str(body)),
                    error_msg=mask_text(str(exc)),
                )
            time.sleep(2)

    assert response is not None
    elapsed = int((time.time() - started) * 1000)
    raw = response.text[:limit]
    parsed = _parse_body(raw)

    details = run_assertions(response.status_code, parsed, assertions)
    apply_extractors(api_info.extractors, parsed, batch_vars)

    status = RESULT_PASSED if all_passed(details) else RESULT_FAILED
    error_msg = None
    if status == RESULT_FAILED:
        try:
            from app.ai.chains.failure_chain import analyze_api_failure

            analysis = analyze_api_failure(
                f"{api_info.method} {url}", response.status_code, raw, json.dumps(details, ensure_ascii=False)
            )
            error_msg = f"[{analysis.failure_type}] {analysis.analysis} | 建议缺陷：{analysis.defect_title}"
        except Exception:
            error_msg = "断言失败，AI 分析未执行"

    return ApiExecutionResult(
        status=status,
        request_url=url,
        request_headers=mask_mapping(dict(response.request.headers)),
        request_body=mask_text(str(body)),
        response_status=response.status_code,
        response_body=raw,
        response_time_ms=elapsed,
        assertion_detail=details,
        error_msg=error_msg,
        variables=batch_vars,
    )
