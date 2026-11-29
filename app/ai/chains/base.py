"""LLM 网关：统一调用、重试、脱敏、日志与无密钥降级。"""
import base64
import hashlib
import json
import logging
import time
from dataclasses import dataclass
from pathlib import Path

from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate

from app.core.db import SessionLocal
from app.core.settings import settings
from app.core.security import mask_text
from app.models.logs import LLMCallLog

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    text: str
    tokens: int = 0
    duration_ms: int = 0
    fallback: bool = False


def digest(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()[:32]


def image_data_uri(path: str | None) -> str | None:
    if not path:
        return None
    file = Path(path)
    if not file.is_absolute():
        file = settings.screenshot_dir / file
    if not file.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(file.read_bytes()).decode()


class LLMGateway:
    def __init__(self):
        self._models = {}

    def _model(self, stage: str):
        from langchain_openai import ChatOpenAI

        if stage not in self._models:
            model_name = settings.vision_model if stage in ("scene_recognize", "ui_assert") else settings.llm_model
            self._models[stage] = ChatOpenAI(
                model=model_name,
                api_key=settings.llm_api_key,
                base_url=settings.llm_base_url,
                temperature=0.2,
                max_tokens=4096,
                timeout=60,
                max_retries=1,
            )
        return self._models[stage]

    def invoke(
        self,
        stage: str,
        messages: list[tuple[str, str]],
        variables: dict,
        image_path: str | None = None,
    ) -> LLMResponse:
        started = time.time()
        prompt = ChatPromptTemplate.from_messages(messages)
        formatted = prompt.format_prompt(**variables).to_messages()

        if not settings.llm_api_key:
            text = self._fallback(stage, variables)
            self._log(stage, "", text, 0, int((time.time() - started) * 1000), "fallback")
            return LLMResponse(text=text, fallback=True)

        try:
            if image_path:
                uri = image_data_uri(image_path)
                if uri and formatted[-1].type == "human":
                    formatted[-1] = HumanMessage(content=[
                        {"type": "text", "text": formatted[-1].content},
                        {"type": "image_url", "image_url": {"url": uri}},
                    ])
            result = self._model(stage).invoke(formatted)
            text = result.content if isinstance(result.content, str) else json.dumps(result.content, ensure_ascii=False)
            tokens = int((result.usage_metadata or {}).get("total_tokens", 0))
            self._log(stage, str(formatted), text, tokens, int((time.time() - started) * 1000), "success")
            return LLMResponse(text=text, tokens=tokens, duration_ms=int((time.time() - started) * 1000))
        except Exception as exc:
            logger.warning("模型调用失败（%s）：%s", stage, exc)
            self._log(stage, str(formatted), str(exc), 0, int((time.time() - started) * 1000), "failed")
            raise

    def _log(self, stage, prompt, response, tokens, duration_ms, status) -> None:
        try:
            with SessionLocal() as db:
                db.add(LLMCallLog(
                    stage=stage,
                    model_name=settings.vision_model if stage in ("scene_recognize", "ui_assert") else settings.llm_model,
                    prompt_digest=digest(mask_text(prompt))[:255],
                    response_digest=digest(response)[:255],
                    tokens=tokens,
                    duration_ms=duration_ms,
                    status=status,
                ))
                db.commit()
        except Exception as exc:
            logger.debug("LLM 日志写入失败：%s", exc)

    @staticmethod
    def _fallback(stage: str, variables: dict) -> str:
        """未配置密钥时不编造结论：生成空资产或待复核结论。"""
        fallbacks = {
            "requirement_analysis": {
                "module": "待确认", "objective": "未配置模型密钥，未执行 AI 需求分析",
                "business_rules": [], "test_points": [], "preconditions": [],
                "ambiguities": ["请配置 LLM_API_KEY 后重新生成"],
            },
            "case_gen": {"cases": []},
            "api_case_gen": {"collection_name": "AI 生成集合", "apis": [], "cases": []},
            "scene_recognize": {
                "scene_name": "待确认", "page_type": "未知", "elements": [],
                "test_points": [], "visible_text_summary": "未配置模型密钥，未执行场景识别",
            },
            "ui_assert": {
                "status": "pending_review", "comment": "未配置模型密钥，AI 未参与判定，需人工复核",
                "failure_reason": "", "evidence": [],
            },
            "failure_analysis": {
                "failure_type": "server_error", "analysis": "未配置模型密钥，未执行 AI 失败分析",
                "defect_title": "待人工分析", "repro_steps": [], "suggestion": "请配置 LLM_API_KEY",
            },
            "report_gen": (
                "# 测试报告（降级生成）\n\n"
                "未配置模型密钥，已跳过 AI 语言组织。以下统计由执行结果直接聚合：\n\n"
                f"{variables.get('summary_stats', '')}\n\n"
                "## 失败用例明细\n\n"
                f"{variables.get('failed_list', '')}\n\n"
                "> 结论：待人工复核。\n"
            ),
        }
        if stage == "report_gen":
            return fallbacks[stage]
        return json.dumps(fallbacks.get(stage, {}), ensure_ascii=False)


gateway = LLMGateway()
