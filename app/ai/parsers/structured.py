"""JSON 提取与结构化校验，失败进入重试链。"""
import json
import logging
from typing import TypeVar

from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


def extract_json(text: str) -> dict:
    if not text:
        raise ValueError("模型返回为空")
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("模型返回中未找到 JSON 对象")
    return json.loads(cleaned[start:end + 1])


def parse_model(text: str, schema: type[T]) -> T:
    return schema.model_validate(extract_json(text))


def parse_with_retry(invoke, schema: type[T], max_retries: int = 2) -> tuple[T, int]:
    """invoke() 返回模型文本；校验失败则重试，最多 max_retries 次。"""
    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            text = invoke()
            return parse_model(text, schema), attempt
        except (ValueError, ValidationError, json.JSONDecodeError) as exc:
            last_error = exc
            logger.warning("结构化输出解析失败（第 %d 次）：%s", attempt + 1, exc)
    raise ValueError(f"模型输出连续 {max_retries + 1} 次未通过 Schema 校验：{last_error}")
