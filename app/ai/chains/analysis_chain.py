"""需求分析链。"""
from app.ai.chains.base import gateway
from app.ai.parsers.schemas import RequirementAnalysis
from app.ai.parsers.structured import parse_with_retry
from app.ai.prompts.templates import (
    REQUIREMENT_ANALYSIS_HUMAN,
    REQUIREMENT_ANALYSIS_SYSTEM,
    build_messages,
)


def analyze_requirement(project_name: str, merged_content: str) -> RequirementAnalysis:
    messages = build_messages(REQUIREMENT_ANALYSIS_SYSTEM, REQUIREMENT_ANALYSIS_HUMAN)
    variables = {"project_name": project_name, "merged_content": merged_content[:200 * 1024]}

    def call() -> str:
        return gateway.invoke("requirement_analysis", messages, variables).text

    result, _ = parse_with_retry(call, RequirementAnalysis)
    return result
