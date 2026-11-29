"""汇总报告异步任务：统计实时聚合，AI 只组织语言，多格式导出。"""
import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.ai.chains.report_chain import generate_report_markdown
from app.core.celery_app import celery_app
from app.core.db import SessionLocal
from app.core.settings import settings
from app.models.case import TestCase
from app.models.environment import Environment
from app.models.project import Project
from app.models.report import SummaryReport
from app.models.result import APICaseResult, UICaseResult
from app.models.run import TestRun

logger = logging.getLogger(__name__)


def _collect(db: Session, report: SummaryReport) -> tuple[list[TestRun], list]:
    if report.scope_type == "selected_runs":
        runs = [r for r in (db.get(TestRun, i) for i in report.scope_ids) if r]
    else:
        query = db.query(TestRun).filter(TestRun.project_id == report.project_id)
        if report.scope_type == "selected_cases":
            query = query.filter(TestRun.case_ids.contains(report.scope_ids))
        runs = query.order_by(TestRun.id.desc()).limit(100).all()
    return runs, list(dict.fromkeys(case_id for r in runs for case_id in r.case_ids))


def _stats_table(stats: dict) -> str:
    lines = [
        "| 指标 | 数值 |", "| --- | --- |",
        f"| 用例总数 | {stats['total']} |",
        f"| 通过 | {stats['passed']} |",
        f"| 失败 | {stats['failed']} |",
        f"| 阻塞 | {stats['blocked']} |",
        f"| 错误 | {stats['error']} |",
        f"| 通过率 | {stats['pass_rate']}% |",
    ]
    return "\n".join(lines)


def _failed_table(db: Session, run_ids: list[int], cases: dict) -> str:
    lines = ["| 用例 | 类型 | 预期 | 实际/原因 | 证据 |", "| --- | --- | --- | --- | --- |"]
    for model, kind in ((UICaseResult, "ui"), (APICaseResult, "api")):
        results = db.query(model).filter(
            model.run_id.in_(run_ids), model.status.in_(("failed", "error"))
        ).all() if run_ids else []
        for r in results:
            case = cases.get(r.case_id)
            actual = getattr(r, "llm_comment", None) or getattr(r, "error_msg", None) or ""
            evidence = getattr(r, "final_snapshot_path", None) or (
                "请求/响应报文" if kind == "api" else "分步截图"
            )
            lines.append(
                f"| {case.case_name if case else r.case_id} | {kind} | "
                f"{(case.expected if case else '')[:60]} | {str(actual)[:120]} | {evidence} |"
            )
    return "\n".join(lines[:202])


def _export(markdown: str, project_id: int, report_id: int, formats: list[str]) -> dict:
    import markdown as md

    settings.report_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    paths = {}
    for fmt in formats or ["docx", "md", "html"]:
        name = f"report_p{project_id}_r{report_id}_{stamp}.{fmt}"
        target = settings.report_dir / name
        if fmt == "md":
            target.write_text(markdown, encoding="utf-8")
        elif fmt == "html":
            body = md.markdown(markdown, extensions=["tables", "fenced_code"])
            target.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><title>测试报告</title></head>"
                f"<body>{body}</body></html>", encoding="utf-8"
            )
        elif fmt == "docx":
            from docx import Document

            doc = Document()
            for line in markdown.splitlines():
                if line.startswith("#### "):
                    doc.add_heading(line[5:], level=3)
                elif line.startswith("### "):
                    doc.add_heading(line[4:], level=2)
                elif line.startswith("## "):
                    doc.add_heading(line[3:], level=1)
                elif line.startswith("# "):
                    doc.add_heading(line[2:], level=0)
                elif line.startswith("|"):
                    doc.add_paragraph(line)
                elif line.strip():
                    doc.add_paragraph(line)
            doc.save(str(target))
        else:
            continue
        paths[fmt] = name
    return paths


@celery_app.task(bind=True, name="app.tasks.report_tasks.generate_report")
def generate_report(self, report_id: int, export_formats: list[str] | None = None, task_id: int | None = None) -> dict:
    db = SessionLocal()
    try:
        report = db.get(SummaryReport, report_id)
        if not report:
            raise ValueError("报告不存在")
        report.status = "generating"
        db.commit()

        runs, case_ids = _collect(db, report)
        cases = {c.id: c for c in db.query(TestCase).filter(TestCase.id.in_(case_ids)).all()} if case_ids else {}
        total = sum(r.total for r in runs)
        passed = sum(r.passed for r in runs)
        failed = sum(r.failed for r in runs)
        blocked = sum(r.blocked for r in runs)
        error = sum(r.error for r in runs)
        stats = {
            "total": total, "passed": passed, "failed": failed,
            "blocked": blocked, "error": error,
            "pass_rate": round(passed / total * 100, 2) if total else 0.0,
        }
        run_ids = [r.id for r in runs]
        project = db.get(Project, report.project_id)
        env_names = {e.id: e.env_name for e in db.query(Environment).filter(
            Environment.project_id == report.project_id
        ).all()}

        body = generate_report_markdown({
            "project_name": project.name if project else "",
            "env_name": ", ".join(sorted(set(env_names.get(r.env_id, "") for r in runs))),
            "scope_description": f"{report.scope_type}: {report.scope_ids}",
            "summary_stats": _stats_table(stats),
            "failed_list": _failed_table(db, run_ids, cases),
            "api_perf": f"共 {len(run_ids)} 个批次，接口结果由看板实时统计。",
            "failure_analysis": "低置信度结论已标注待人工复核，不计入确定缺陷。",
        })
        paths = _export(body, report.project_id, report.id, export_formats or ["docx", "md", "html"])
        report.content_md = body
        report.file_path_docx = paths.get("docx")
        report.file_path_md = paths.get("md")
        report.file_path_html = paths.get("html")
        report.status = "success"
        db.commit()
        return {"report_id": report_id, "status": "success", "files": paths}
    except Exception as exc:
        db.rollback()
        report = db.get(SummaryReport, report_id)
        if report:
            report.status = "failed"
            db.commit()
        logger.exception("报告生成失败")
        raise
    finally:
        db.close()
