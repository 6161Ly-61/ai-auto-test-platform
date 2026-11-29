"""UI / 接口用例生成链。"""
import json

from app.ai.chains.base import gateway
from app.ai.parsers.schemas import ApiDocResult, CaseList
from app.ai.parsers.structured import parse_with_retry
from app.ai.prompts.templates import (
    API_DOC_HUMAN, API_DOC_SYSTEM, UI_CASE_GEN_HUMAN, UI_CASE_GEN_SYSTEM, build_messages,
)


def generate_ui_cases(project_name: str, analysis) -> CaseList:
    analysis_json = analysis.model_dump_json() if hasattr(analysis, "model_dump_json") else json.dumps(analysis, ensure_ascii=False)
    variables = {"project_name": project_name, "analysis_json": analysis_json}
    messages = build_messages(UI_CASE_GEN_SYSTEM, UI_CASE_GEN_HUMAN)

    def call() -> str:
        return gateway.invoke("case_gen", messages, variables).text

    result, _ = parse_with_retry(call, CaseList)
    return result


def generate_api_cases(project_name: str, api_doc_content: str) -> ApiDocResult:
    variables = {"project_name": project_name, "api_doc_content": api_doc_content[:200 * 1024]}
    messages = build_messages(API_DOC_SYSTEM, API_DOC_HUMAN)

    def call() -> str:
        return gateway.invoke("api_case_gen", messages, variables).text

    result, _ = parse_with_retry(call, ApiDocResult)
    return result
