"""平台自身单元测试：不依赖外部服务。"""
from app.ai.prompts.templates import (
    UI_ASSERT_HUMAN, UI_ASSERT_SYSTEM, build_messages,
)
from app.executors.assertion_engine import all_passed, run_assertions
from app.executors.variable_pool import extract, merge_variables, render
from app.models import _enums as enums


def test_variable_render_and_priority():
    variables = merge_variables({"token": "env-token", "base": "https://demo.com"}, {"token": "batch-token"})
    assert variables["token"] == "batch-token"
    assert render("${base}/api?t=${token}", variables) == "https://demo.com/api?t=batch-token"
    assert render({"a": ["${token}"]}, variables) == {"a": ["batch-token"]}


def test_extract_jsonpath_and_regex():
    body = {"code": 0, "data": {"token": "abc123"}}
    assert extract("data.token", body) == "abc123"
    assert extract("(\\d+)", "order-9527", source="regex") == "9527"


def test_assertion_engine():
    body = {"code": 0, "data": {"list": [1, 2, 3], "phone": "13800138000"}}
    details = run_assertions(200, body, [
        {"type": "status_code", "expect": 200},
        {"type": "field_exists", "path": "data.token"},
        {"type": "equals", "path": "code", "expect": 0},
        {"type": "length", "path": "data.list", "op": ">=", "expect": 3},
        {"type": "type", "path": "data.list", "expect": "array"},
        {"type": "regex", "path": "data.phone", "pattern": "^1[3-9]\\d{9}$"},
    ])
    assert [d["passed"] for d in details] == [True, False, True, True, True, True]
    assert not all_passed(details)


def test_failed_assertion_short_circuit():
    details = run_assertions(401, {}, [{"type": "status_code", "expect": 200}])
    assert not all_passed(details)


def test_prompt_brace_escaping():
    messages = build_messages(UI_ASSERT_SYSTEM, UI_ASSERT_HUMAN)
    system = messages[0][1]
    human = messages[1][1]
    assert '"status": "passed|failed|pending_review"' in system
    assert "{{" in system and "}}" in system  # JSON 对象花括号已转义
    assert "{expected}" in human
    assert "{page_text}" in human


def test_enums_include_pending_review():
    assert "pending_review" in enums.RESULT_STATUS_CHOICES
    assert enums.RESULT_BLOCKED == "blocked"
    assert enums.BLOCKING_RESULTS == ("failed", "blocked", "error")
