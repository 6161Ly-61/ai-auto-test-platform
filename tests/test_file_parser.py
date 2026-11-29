"""附件解析测试：Excel（xlsx）、CSV、旧版格式拦截。"""
from datetime import datetime
from types import SimpleNamespace

import pytest

from app.core.response import APIError
from app.services.export_service import cases_to_xlsx
from app.services.file_parser import parse_attachment


def _sample_cases():
    return [
        SimpleNamespace(
            id=1, case_name="登录成功校验", case_type="api", exec_engine="http",
            priority="P1", review_status="approved", precondition="账号已注册",
            steps=[{"step": "调用登录接口", "url": "/api/login"}], expected="返回 token",
            assertions="status_code == 200", tags=["登录", "冒烟"], current_version=1,
            created_at=datetime(2026, 11, 29, 10, 0),
        ),
        SimpleNamespace(
            id=2, case_name="密码错误提示", case_type="ui", exec_engine="browser",
            priority="P2", review_status="pending", precondition="",
            steps=[{"step": "打开登录页", "url": "/login"}, {"step": "输入错误密码", "url": ""}],
            expected="提示密码错误", assertions="", tags=None, current_version=1,
            created_at=None,
        ),
    ]


def test_parse_xlsx_extracts_cell_text():
    """导出的 xlsx 能被重新解析，且保留中文用例名与表头。"""
    content = cases_to_xlsx(_sample_cases())
    parsed = parse_attachment("需求.xlsx", "/tmp/x.xlsx", content)

    assert parsed.status == "success"
    assert "用例名称" in parsed.text
    assert "登录成功校验" in parsed.text
    assert "密码错误提示" in parsed.text


def test_parse_csv_handles_bom_and_chinese():
    content = "\ufeff需求编号,功能,描述\nR-001,登录,手机号加密码可登录\n".encode("utf-8")
    parsed = parse_attachment("需求.csv", "/tmp/x.csv", content)

    assert parsed.status == "success"
    assert "手机号加密码可登录" in parsed.text


def test_legacy_xls_rejected_with_hint():
    with pytest.raises(APIError) as exc:
        parse_attachment("旧表.xls", "/tmp/x.xls", b"\xd0\xcf\x11\xe0")
    assert "xlsx" in str(exc.value)


def test_unknown_suffix_lists_supported_types():
    with pytest.raises(APIError) as exc:
        parse_attachment("图片.png", "/tmp/x.png", b"\x89PNG")
    assert "xlsx" in str(exc.value)
