"""接口断言引擎：8 类断言，逐条记录实际值、预期值与结论。"""
import re
from typing import Any

from app.executors.variable_pool import extract

_COMPARE = {
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b,
    "=": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
}


def _entry(assertion: dict, passed: bool, actual: Any, message: str = "") -> dict:
    return {
        "type": assertion.get("type"),
        "expect": assertion.get("expect", assertion.get("pattern")),
        "actual": actual,
        "passed": bool(passed),
        "message": message,
    }


def run_assertions(status_code: int, body: Any, assertions: list[dict] | None) -> list[dict]:
    results: list[dict] = []
    for assertion in assertions or []:
        kind = assertion.get("type")
        try:
            if kind == "status_code":
                results.append(_entry(assertion, status_code == assertion.get("expect"), status_code))

            elif kind == "field_exists":
                value = extract(assertion.get("path", ""), body)
                results.append(_entry(assertion, value is not None and value != "", value))

            elif kind == "equals":
                value = extract(assertion.get("path", ""), body)
                expected = assertion.get("expect")
                results.append(_entry(assertion, value == expected, value))

            elif kind == "contains":
                value = extract(assertion.get("path", ""), body)
                expected = str(assertion.get("expect", ""))
                results.append(_entry(assertion, expected in str(value or ""), value))

            elif kind == "length":
                value = extract(assertion.get("path", ""), body)
                length = len(value) if isinstance(value, (str, list, dict)) else -1
                op = assertion.get("op", "==")
                passed = _COMPARE.get(op, _COMPARE["=="])(length, assertion.get("expect", 0))
                results.append(_entry(assertion, passed, length))

            elif kind == "type":
                value = extract(assertion.get("path", ""), body)
                expected = assertion.get("expect")
                mapping = {"string": str, "number": (int, float), "integer": int,
                           "boolean": bool, "array": list, "object": dict, "null": type(None)}
                target = mapping.get(expected, object)
                results.append(_entry(assertion, isinstance(value, target) and target is not object, type(value).__name__))

            elif kind == "schema":
                import jsonschema

                jsonschema.validate(instance=body, schema=assertion.get("schema", {}))
                results.append(_entry(assertion, True, "符合 Schema"))

            elif kind == "regex":
                value = extract(assertion.get("path", ""), body)
                pattern = assertion.get("pattern", "")
                passed = bool(value is not None and re.search(pattern, str(value)))
                results.append(_entry(assertion, passed, value))

            else:
                results.append(_entry(assertion, False, None, f"未知断言类型：{kind}"))
        except Exception as exc:
            results.append(_entry(assertion, False, None, f"断言执行异常：{exc}"))
    return results


def all_passed(details: list[dict]) -> bool:
    return bool(details) and all(d["passed"] for d in details)
