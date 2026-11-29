"""接口失败分析链。"""
from app.ai.chains.base import gateway
from app.ai.parsers.schemas import FailureAnalysis
from app.ai.parsers.structured import parse_with_retry
from app.ai.prompts.templates import FAILURE_ANALYSIS_HUMAN, FAILURE_ANALYSIS_SYSTEM, build_messages


def analyze_api_failure(
    request_summary: str,
    response_status: int,
    response_body: str,
    assertion_detail: str,
) -> FailureAnalysis:
    variables = {
        "request_summary": request_summary[:8000],
        "response_status": str(response_status),
        "response_body": response_body[:32000],
        "assertion_detail": assertion_detail[:8000],
    }
    messages = build_messages(FAILURE_ANALYSIS_SYSTEM, FAILURE_ANALYSIS_HUMAN)

    def call() -> str:
        return gateway.invoke("failure_analysis", messages, variables).text

    result, _ = parse_with_retry(call, FailureAnalysis)
    return result
