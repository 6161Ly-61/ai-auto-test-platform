"""UI 执行器：封装 agent-browser HTTP 服务；服务不可用时降级为只读取证，绝不默认判通过。"""
import base64
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from app.core.response import APIError
from app.core.security import validate_target_url
from app.core.settings import settings
from app.executors.variable_pool import merge_variables, render
from app.models._enums import RESULT_ERROR, RESULT_PENDING_REVIEW

_PLACEHOLDER_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg=="
)


@dataclass
class UIExecutionResult:
    status: str
    actual: str = ""
    llm_comment: str = ""
    confidence: float | None = None
    page_text: str = ""
    screenshots: list[dict] = field(default_factory=list)
    final_snapshot_path: str | None = None
    duration_ms: int = 0


def _save_placeholder(name: str) -> str:
    path = settings.screenshot_dir / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_PLACEHOLDER_PNG)
    return str(path)


def _fallback_execute(url: str, steps: list[dict], run_id: int, project_id: int) -> UIExecutionResult:
    """agent-browser 未启动时的降级取证：仅采集页面文本与占位图，结论为待复核。"""
    stamp = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")
    screenshots = []
    page_text = ""
    try:
        resp = httpx.get(url, timeout=15, follow_redirects=True)
        page_text = resp.text[:100 * 1024]
        for index, step in enumerate(steps or [{"step": "打开页面"}]):
            name = f"ui_p{project_id}_r{run_id}_{stamp}_{index}.png"
            path = _save_placeholder(name)
            screenshots.append({"step_index": index, "step_desc": step.get("step", ""), "path": path})
    except Exception as exc:
        raise APIError(500, f"降级取证失败：{exc}", 500)
    final = screenshots[-1]["path"] if screenshots else None
    return UIExecutionResult(
        status=RESULT_PENDING_REVIEW,
        actual="agent-browser 不可用，已采集页面文本但无法完成页面操作",
        llm_comment="浏览器智能体服务未启动，结果待人工复核",
        page_text=page_text,
        screenshots=screenshots,
        final_snapshot_path=final,
    )


def execute_ui_case(
    case,
    env,
    variables: dict,
    run_id: int,
    project_id: int,
    screenshot_enabled: bool = True,
) -> UIExecutionResult:
    all_vars = merge_variables(env.env_vars, variables)
    url = render(case.steps[0].get("url", "") if case.steps and isinstance(case.steps[0], dict) else
                 (case.precondition or ""), all_vars)
    if not url and env.web_base_url:
        url = env.web_base_url
    validate_target_url(url or "http://localhost")

    started = time.time()
    payload = {
        "url": url,
        "steps": render(case.steps or [], all_vars),
        "expected": case.expected,
        "headless": bool(env.headless),
        "timeout": env.timeout,
        "screenshot": screenshot_enabled,
        "run_id": run_id,
        "project_id": project_id,
    }
    try:
        resp = httpx.post(
            f"{settings.browser_agent_url.rstrip('/')}/run",
            json=payload,
            timeout=env.timeout + 60,
            headers={"Authorization": f"Bearer {settings.browser_agent_token}"} if settings.browser_agent_token else {},
        )
        resp.raise_for_status()
        data = resp.json()
        screenshots = []
        for item in data.get("screenshots") or []:
            path = item.get("path") or _save_placeholder(
                f"ui_p{project_id}_r{run_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}_{item.get('step_index', 0)}.png"
            )
            screenshots.append({
                "step_index": item.get("step_index", 0),
                "step_desc": item.get("step_desc", ""),
                "path": path,
            })
        result = UIExecutionResult(
            status=data.get("status", RESULT_PENDING_REVIEW),
            actual=data.get("page_text", "")[:100 * 1024],
            page_text=data.get("page_text", ""),
            screenshots=screenshots,
            final_snapshot_path=data.get("final_snapshot"),
            duration_ms=data.get("duration_ms", 0),
        )
    except Exception:
        result = _fallback_execute(url, case.steps or [], run_id, project_id)

    if result.status != RESULT_ERROR:
        from app.ai.chains.assert_chain import assert_ui_result

        assertion = assert_ui_result(
            case.expected,
            case.precondition or "",
            result.page_text,
            screenshot_path=result.final_snapshot_path or (result.screenshots[-1]["path"] if result.screenshots else None),
        )
        result.status = assertion.status
        result.llm_comment = assertion.comment + (" | " + assertion.failure_reason if assertion.failure_reason else "")
        result.confidence = 0.5 if not settings.llm_api_key else 0.8
        if result.confidence < settings.ui_assert_confidence_min:
            result.status = RESULT_PENDING_REVIEW

    if not result.duration_ms:
        result.duration_ms = int((time.time() - started) * 1000)
    return result
