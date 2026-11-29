"""UI 结果断言链（多模态）。低置信度一律转 pending_review。"""
from app.ai.chains.base import gateway
from app.ai.parsers.schemas import UIAssertion
from app.ai.parsers.structured import parse_with_retry
from app.ai.prompts.templates import UI_ASSERT_HUMAN, UI_ASSERT_SYSTEM, build_messages
from app.core.settings import settings


def assert_ui_result(
    expected: str,
    precondition: str,
    page_text: str,
    screenshot_path: str | None = None,
    confidence: float | None = None,
) -> UIAssertion:
    variables = {
        "expected": expected,
        "precondition": precondition or "无",
        "page_text": page_text[:100 * 1024],
    }
    messages = build_messages(UI_ASSERT_SYSTEM, UI_ASSERT_HUMAN)

    def call() -> str:
        return gateway.invoke("ui_assert", messages, variables, image_path=screenshot_path).text

    result, _ = parse_with_retry(call, UIAssertion)
    if confidence is not None and confidence < settings.ui_assert_confidence_min:
        result.status = "pending_review"
        result.comment = f"{result.comment}（置信度 {confidence:.2f} 低于阈值，转人工复核）"
    return result
