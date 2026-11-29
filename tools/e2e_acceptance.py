"""全流程验收脚本：从登录、建项目、AI 生成用例、评审、执行、报告到导出，逐项打勾。

用法（先另开一个终端启动被测服务，建议用独立端口和临时数据库）：
    python tools/e2e_acceptance.py http://127.0.0.1:8011

默认被测地址 http://127.0.0.1:8011，可用命令行参数覆盖。
"""
import sys
import time
import uuid

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8011").rstrip("/")
TIMEOUT = httpx.Timeout(60.0)

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    results.append((name, bool(ok), detail))
    print(("  PASS  " if ok else "  FAIL  ") + name + ("  | " + detail if detail else ""))
    return ok


def step(title: str) -> None:
    print("\n== " + title + " ==")


def _make_xlsx(rows: list[list[str]]) -> bytes:
    """用标准库生成最小可用 xlsx，作为上传测试素材（不依赖被测代码）。"""
    import io
    import zipfile
    from xml.sax.saxutils import escape

    def col_name(index: int) -> str:
        name = ""
        index += 1
        while index:
            index, rem = divmod(index - 1, 26)
            name = chr(65 + rem) + name
        return name

    sheet_rows = []
    for r, row in enumerate(rows, 1):
        cells = "".join(
            f'<c r="{col_name(c)}{r}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>'
            for c, v in enumerate(row)
        )
        sheet_rows.append(f'<row r="{r}">{cells}</row>')
    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<sheetData>" + "".join(sheet_rows) + "</sheetData></worksheet>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="需求" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    wb_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
    return buffer.getvalue()


def main() -> int:
    client = httpx.Client(base_url=BASE, timeout=TIMEOUT)

    step("1. 基础可用性")
    r = client.get("/health")
    check("健康检查 /health", r.status_code == 200 and r.json().get("code") == 0, r.text[:80])
    r = client.get("/")
    check("前端首页 / 可打开", r.status_code == 200 and "测试平台" in r.text, f"HTTP {r.status_code}")
    r = client.get("/web/js/app.js")
    check("前端脚本可加载", r.status_code == 200 and len(r.text) > 1000, f"{len(r.text)} 字节")

    step("2. 登录与账号")
    r = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    ok = r.status_code == 200 and r.json().get("code") == 0
    token = r.json().get("data", {}).get("access_token", "") if ok else ""
    check("管理员登录", ok and bool(token), r.text[:80])
    if not token:
        print("\n登录失败，后续流程无法继续。")
        return 1
    client.headers["Authorization"] = f"Bearer {token}"
    r = client.get("/api/auth/me")
    check("查看当前账号", r.status_code == 200 and r.json().get("code") == 0, r.text[:80])

    step("3. 新建项目（含地址配置）")
    pname = f"全流程验收-{uuid.uuid4().hex[:6]}"
    r = client.post("/api/projects", json={
        "name": pname,
        "description": "自动化验收临时项目",
        "web_base_url": "https://demo.com",
        "api_base_url": "https://api.demo.com",
        "api_doc_url": "https://demo.com/docs",
    })
    ok = r.status_code == 200 and r.json().get("code") == 0
    pid = r.json().get("data", {}).get("id") if ok else None
    check("新建项目", ok and pid, r.text[:100])
    if not pid:
        return 1

    r = client.get(f"/api/projects/{pid}/envs")
    envs = r.json().get("data") or []
    env_ok = bool(envs) and envs[0].get("web_base_url") == "https://demo.com" and envs[0].get("api_base_url") == "https://api.demo.com"
    check("项目地址自动写入默认环境", env_ok, str(envs[:1])[:120])
    env_id = envs[0]["id"] if envs else None

    r = client.get("/api/projects?page=1&page_size=200")
    names = [p.get("name") for p in (r.json().get("data", {}).get("items") or [])]
    check("项目列表包含新项目", pname in names, f"共 {len(names)} 个项目")

    step("4. AI 指令工作台：文本生成用例")
    need_text = (
        "登录功能需求：\n"
        "1. 输入正确的用户名和密码可以登录成功，跳转到工作台首页；\n"
        "2. 密码错误时提示“密码错误”，停留在登录页；\n"
        "3. 用户名为空时提示“请输入用户名”。\n"
    )
    r = client.post(f"/api/projects/{pid}/requirements", params={"text_content": need_text})
    ok = r.status_code == 200 and r.json().get("code") == 0
    data = r.json().get("data", {}) if ok else {}
    task_id = data.get("task_id")
    req_id = data.get("requirement_id")
    check("提交需求（文本）", ok and req_id and task_id, r.text[:120])

    case_count = 0
    if task_id:
        status = ""
        for _ in range(60):
            time.sleep(1)
            tr = client.get(f"/api/generation-tasks/{task_id}", params={"project_id": pid})
            tdata = tr.json().get("data", {}) if tr.json().get("code") == 0 else {}
            status = tdata.get("status", "")
            if status in ("success", "failed"):
                case_count = int((tdata.get("result") or {}).get("case_count", 0))
                break
        check("用例生成任务完成", status == "success", f"status={status}")

    r = client.get(f"/api/projects/{pid}/cases", params={"page": 1, "page_size": 200})
    items = r.json().get("data", {}).get("items") or []
    check("生成的用例已同步到用例列表", len(items) > 0, f"共 {len(items)} 条")

    step("5. 附件上传生成用例（Excel）")
    fname = "购物车需求.xlsx"
    content = _make_xlsx([
        ["需求编号", "功能", "描述"],
        ["R-001", "购物车加购", "加入商品后购物车金额正确累加"],
        ["R-002", "购物车删除", "删除商品后金额相应减少"],
    ])
    r = client.post(
        f"/api/projects/{pid}/requirements",
        files=[("files", (fname, content, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))],
    )
    ok = r.status_code == 200 and r.json().get("code") == 0
    t2 = r.json().get("data", {}).get("task_id") if ok else None
    check("上传附件提交需求", ok and bool(t2), r.text[:120])
    if t2:
        st = ""
        for _ in range(60):
            time.sleep(1)
            tr = client.get(f"/api/generation-tasks/{t2}", params={"project_id": pid})
            st = (tr.json().get("data") or {}).get("status", "") if tr.json().get("code") == 0 else ""
            if st in ("success", "failed"):
                break
        check("附件需求生成任务完成", st == "success", f"status={st}")

    r = client.get(f"/api/requirements/{req_id}", params={"project_id": pid})
    check("查看需求详情", r.status_code == 200 and r.json().get("code") == 0, r.text[:80])

    r = client.get(f"/api/projects/{pid}/cases", params={"page": 1, "page_size": 200})
    items = r.json().get("data", {}).get("items") or []
    # 平台设计：AI/规则生成的用例自动进入"可执行"状态，用户仍可修改或驳回
    check("生成用例可直接执行（自动评审通过）",
          bool(items) and all(c.get("review_status") == "approved" for c in items),
          str({c.get("review_status") for c in items}))

    step("6. 用例评审（通过后才可执行）")
    approved = 0
    for c in items:
        rr = client.post(
            f"/api/cases/{c['id']}/review",
            params={"project_id": pid},
            json={"decision": "approved", "comment": "验收自动评审"},
        )
        if rr.status_code == 200 and rr.json().get("code") == 0:
            approved += 1
    check("批量评审通过", approved == len(items), f"{approved}/{len(items)}")

    r = client.get(f"/api/projects/{pid}/cases", params={"page": 1, "page_size": 200})
    items = r.json().get("data", {}).get("items") or []
    check("用例状态变为已通过", all(c.get("review_status") == "approved" for c in items), str({c["review_status"] for c in items}))

    step("7. 用例导出 Excel")
    r = client.get(f"/api/projects/{pid}/cases/export")
    check("导出 Excel（.xlsx）", r.status_code == 200 and r.content[:2] == b"PK" and len(r.content) > 500, f"{len(r.content)} 字节")

    step("8. 测试套件")
    r = client.post(f"/api/projects/{pid}/suites", json={
        "name": "验收套件",
        "suite_type": "smoke",
        "items": [{"case_id": c["id"], "sort_order": i + 1} for i, c in enumerate(items[:2])],
    })
    ok = r.status_code == 200 and r.json().get("code") == 0
    suite_id = (r.json().get("data") or {}).get("id") if ok else None
    check("新建套件", ok and suite_id, r.text[:100])
    r = client.get(f"/api/projects/{pid}/suites")
    check("查看套件列表", r.status_code == 200 and r.json().get("code") == 0, r.text[:80])

    step("9. 勾选用例发起执行（自动生成报告）")
    run_case_ids = [c["id"] for c in items[:2]]
    r = client.post(f"/api/runs", params={"project_id": pid}, json={"case_ids": run_case_ids})
    ok = r.status_code == 200 and r.json().get("code") == 0
    run_id = (r.json().get("data") or {}).get("run_id") if ok else None
    check("发起执行", ok and run_id, r.text[:120])

    run_status = ""
    if run_id:
        for _ in range(180):
            time.sleep(1)
            rr = client.get(f"/api/runs/{run_id}", params={"project_id": pid})
            rd = rr.json().get("data") or {}
            run_status = rd.get("status", "")
            if run_status not in ("queued", "running", ""):
                break
        check("执行批次结束（非卡死）", run_status in ("success", "partial", "failed"), f"status={run_status}")

    r = client.get(f"/api/runs/{run_id}/results", params={"project_id": pid})
    payload = r.json().get("data") or {}
    if isinstance(payload, dict):
        res_items = list(payload.get("ui") or []) + list(payload.get("api") or [])
    else:
        res_items = payload
    check("能查到每条用例结果", r.status_code == 200 and len(res_items) > 0, f"{len(res_items)} 条")
    ui_res_ids = [x.get("id") for x in (payload.get("ui") or [])] if isinstance(payload, dict) else []
    if res_items:
        st = {i.get("status") for i in res_items}
        check("结果状态明确（不会假装通过）", bool(st) and st <= {"passed", "failed", "blocked", "error", "pending_review"}, str(st))

    step("10. 测试报告")
    r = client.get("/api/reports", params={"project_id": pid})
    reports = r.json().get("data") or []
    if isinstance(reports, dict):
        reports = reports.get("items") or []
    check("执行后自动生成报告", len(reports) > 0, f"{len(reports)} 份")
    if reports:
        rid = reports[0]["id"]
        # 报告文件由后台任务生成，等它完成再下载（前端也是轮询等待）
        rep_status = reports[0].get("status", "")
        for _ in range(120):
            if rep_status in ("success", "failed"):
                break
            time.sleep(1)
            rr = client.get(f"/api/reports/{rid}", params={"project_id": pid})
            rep_status = (rr.json().get("data") or {}).get("status", "") if rr.json().get("code") == 0 else ""
        check("报告生成任务完成", rep_status == "success", f"status={rep_status}")
        for fmt, keyword in (("docx", b"PK"), ("md", None), ("html", b"<")):
            rr = client.get(f"/api/reports/{rid}/download", params={"project_id": pid, "format": fmt})
            ok = rr.status_code == 200 and len(rr.content) > 100
            if ok and keyword:
                ok = rr.content[:2].startswith(keyword) or keyword in rr.content[:200]
            check(f"下载报告 {fmt}", ok, f"{len(rr.content)} 字节")

    step("11. 质量看板与缺陷")
    r = client.get(f"/api/projects/{pid}/dashboard")
    check("质量看板数据", r.status_code == 200 and r.json().get("code") == 0, r.text[:100])
    r = client.get("/api/defects", params={"project_id": pid})
    check("缺陷列表可访问", r.status_code == 200 and r.json().get("code") == 0, r.text[:80])

    step("12. 删除测试用例")
    r = client.post(f"/api/projects/{pid}/cases", json={
        "case_name": "待删除的临时用例", "case_type": "ui", "expected": "可删除", "priority": "P2",
    })
    ok = r.status_code == 200 and r.json().get("code") == 0
    del_id = (r.json().get("data") or {}).get("id") if ok else None
    check("新建一条临时用例", ok and del_id, r.text[:100])
    if del_id:
        rr = client.delete(f"/api/cases/{del_id}", params={"project_id": pid})
        check("删除未执行的用例成功", rr.status_code == 200 and rr.json().get("code") == 0, rr.text[:100])
        rr = client.get(f"/api/projects/{pid}/cases", params={"page": 1, "page_size": 200})
        ids = [c["id"] for c in (rr.json().get("data", {}).get("items") or [])]
        check("删除后列表不再出现", del_id not in ids, f"剩余 {len(ids)} 条")

    if run_case_ids:
        rr = client.delete(f"/api/cases/{run_case_ids[0]}", params={"project_id": pid})
        check("已执行用例禁止删除（保护报告）", rr.status_code == 400, rr.text[:100])

    step("13. 缺陷登记、修改状态与复测")
    defect_id = None
    if ui_res_ids:
        r = client.post("/api/defects", params={"project_id": pid}, json={
            "case_result_id": ui_res_ids[0],
            "result_type": "ui",
            "title": "验收缺陷：登录结果待人工复核",
            "description": "自动化验收时登记，用于验证缺陷流程",
        })
        ok = r.status_code == 200 and r.json().get("code") == 0
        defect_id = (r.json().get("data") or {}).get("id") if ok else None
        check("从测试结果登记缺陷", ok and defect_id, r.text[:120])
    if defect_id:
        r = client.get("/api/defects", params={"project_id": pid})
        titles = [d.get("title") for d in (r.json().get("data") or [])]
        check("缺陷列表出现新缺陷", any("验收缺陷" in (t or "") for t in titles), f"共 {len(titles)} 条")
        r = client.put(f"/api/defects/{defect_id}", params={"project_id": pid}, json={"status": "fixed", "assignee": "admin"})
        check("修改缺陷状态", r.status_code == 200 and r.json().get("code") == 0, r.text[:100])
        r = client.post(f"/api/defects/{defect_id}/retest", params={"project_id": pid})
        check("缺陷复测可发起", r.status_code == 200 and r.json().get("code") == 0, r.text[:100])

    step("14. 保护性校验")
    r = client.delete(f"/api/projects/{pid}", params={})
    check("有数据的项目禁止直接删除", r.status_code == 400, r.text[:100])
    r = client.get("/api/not-exist-endpoint")
    check("不存在的接口返回 404", r.status_code == 404, f"HTTP {r.status_code}")

    step("验收结果汇总")
    passed = sum(1 for _, ok, _ in results if ok)
    failed = [(n, d) for n, ok, d in results if not ok]
    print(f"\n通过 {passed}/{len(results)} 项")
    for n, d in failed:
        print(f"  - 未通过：{n}  {d}")
    return 0 if not failed else 2


if __name__ == "__main__":
    sys.exit(main())
