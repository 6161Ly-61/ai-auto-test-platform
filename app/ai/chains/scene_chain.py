"""页面场景识别链（多模态）。"""
from app.ai.chains.base import gateway
from app.ai.parsers.schemas import SceneRecognition
from app.ai.parsers.structured import parse_with_retry
from app.ai.prompts.templates import (
    SCENE_RECOGNIZE_HUMAN, SCENE_RECOGNIZE_SYSTEM, build_messages,
)


def recognize_scene(url: str, page_text: str, screenshot_path: str | None = None) -> SceneRecognition:
    variables = {"url": url, "page_text": page_text[:100 * 1024]}
    messages = build_messages(SCENE_RECOGNIZE_SYSTEM, SCENE_RECOGNIZE_HUMAN)

    def call() -> str:
        return gateway.invoke("scene_recognize", messages, variables, image_path=screenshot_path).text

    result, _ = parse_with_retry(call, SceneRecognition)
    return result
