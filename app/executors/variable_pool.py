"""两层变量池：环境变量只读，批次变量优先；支持响应提取。"""
import re
from typing import Any

_VAR = re.compile(r"\$\{([^}]+)\}")


def render(value: Any, variables: dict[str, Any]) -> Any:
    if isinstance(value, str):
        def replace(match: re.Match) -> str:
            name = match.group(1).strip()
            return str(variables.get(name, match.group(0)))
        return _VAR.sub(replace, value)
    if isinstance(value, dict):
        return {k: render(v, variables) for k, v in value.items()}
    if isinstance(value, list):
        return [render(v, variables) for v in value]
    return value


def merge_variables(env_vars: dict | None, batch_vars: dict | None) -> dict:
    result = dict(env_vars or {})
    result.update(batch_vars or {})
    return result


def _normalize_path(path: str) -> str:
    if not path:
        return "$"
    return path if path.startswith("$") else "$." + path.lstrip(".")


def extract(path: str, body: Any, source: str = "jsonpath") -> Any:
    """按 JSONPath / JMESPath / 正则从响应体提取值。"""
    if source == "regex":
        if not isinstance(body, str):
            import json
            body = json.dumps(body, ensure_ascii=False)
        match = re.search(path, body)
        return match.group(1) if match and match.groups() else (match.group(0) if match else None)
    if source == "jmespath":
        try:
            import jmespath
            return jmespath.search(path, body)
        except ImportError:
            pass
    from jsonpath_ng.ext import parse

    matches = [m.value for m in parse(_normalize_path(path)).find(body)]
    if not matches:
        return None
    return matches[0] if len(matches) == 1 else matches


def apply_extractors(extractors: list[dict] | None, body: Any, batch_vars: dict) -> dict:
    for ext in extractors or []:
        name = ext.get("name") or ext.get("target_var")
        if not name:
            continue
        value = extract(ext.get("path", ""), body, ext.get("source", "jsonpath"))
        batch_vars[ext.get("target_var") or name] = value
    return batch_vars
