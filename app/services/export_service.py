"""用例导出：用标准库生成 xlsx（zip+xml），零第三方依赖。"""
import io
import json
import zipfile
from datetime import datetime
from xml.sax.saxutils import escape

from app.models._enums import REVIEW_APPROVED


def _col_name(idx: int) -> str:
    s = ""
    idx += 1
    while idx:
        idx, rem = divmod(idx - 1, 26)
        s = chr(65 + rem) + s
    return s


def _cell(value, r: int, c: int) -> str:
    ref = f"{_col_name(c)}{r}"
    if value is None:
        value = ""
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    text = escape(str(value))
    return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'


def cases_to_xlsx(cases) -> bytes:
    """把用例列表导出为 Excel 文件字节。"""
    headers = [
        "用例编号", "用例名称", "类型", "执行引擎", "优先级", "评审状态",
        "前置条件", "操作步骤", "预期结果", "断言", "标签", "版本", "创建时间",
    ]
    rows = [headers]
    for c in cases:
        steps = c.steps or []
        step_text = "\n".join(
            f"{i}. {s.get('step', '')}" + (f"  [{s.get('url')}]" if s.get("url") else "")
            for i, s in enumerate(steps, 1)
        ) if isinstance(steps, list) else str(steps)
        rows.append([
            c.id, c.case_name,
            "界面测试" if c.case_type == "ui" else "接口测试",
            c.exec_engine, c.priority,
            "已通过" if c.review_status == REVIEW_APPROVED else c.review_status,
            c.precondition or "", step_text, c.expected,
            c.assertions or "", ", ".join(c.tags or []) if isinstance(c.tags, list) else "",
            c.current_version,
            c.created_at.strftime("%Y-%m-%d %H:%M") if c.created_at else "",
        ])

    sheet_rows = []
    for r, row in enumerate(rows, 1):
        cells = "".join(_cell(v, r, c) for c, v in enumerate(row))
        sheet_rows.append(f'<row r="{r}">{cells}</row>')
    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetData>' + "".join(sheet_rows) + '</sheetData></worksheet>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        '</Types>'
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        '</Relationships>'
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="测试用例" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        '</Relationships>'
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", workbook)
        z.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        z.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


def export_filename(prefix: str = "测试用例") -> str:
    return f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
