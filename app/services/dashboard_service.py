"""质量看板统计：全部由执行结果实时聚合。"""
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.case import TestCase
from app.models.result import APICaseResult
from app.models.run import TestRun
from app.services.service_common import ensure_project_access


def get_dashboard(db: Session, project_id: int, days: int = 30, env_id: int | None = None) -> dict:
    ensure_project_access(db, project_id)
    since = datetime.utcnow() - timedelta(days=days)
    query = db.query(TestRun).filter(TestRun.project_id == project_id, TestRun.created_at >= since)
    if env_id:
        query = query.filter(TestRun.env_id == env_id)
    runs = query.order_by(TestRun.created_at).all()

    daily = defaultdict(lambda: {"total": 0, "passed": 0})
    for run in runs:
        key = run.created_at.strftime("%Y-%m-%d")
        daily[key]["total"] += run.total
        daily[key]["passed"] += run.passed
    trend = [
        {"date": d, "total": v["total"], "passed": v["passed"],
         "pass_rate": round(v["passed"] / v["total"] * 100, 2) if v["total"] else 0.0}
        for d, v in sorted(daily.items())
    ]

    run_ids = [r.id for r in runs]
    cases = {c.id: c for c in db.query(TestCase).filter(TestCase.project_id == project_id).all()}

    failures = Counter()
    priority = defaultdict(lambda: {"total": 0, "passed": 0})
    p0_streak = Counter()
    if run_ids:
        for result in db.query(APICaseResult).filter(APICaseResult.run_id.in_(run_ids)).all():
            case = cases.get(result.case_id)
            name = case.case_name if case else f"用例{result.case_id}"
            if result.status == "failed":
                failures[name] += 1
            if case:
                priority[case.priority]["total"] += 1
                if result.status == "passed":
                    priority[case.priority]["passed"] += 1
                if case.priority == "P0" and result.status == "failed":
                    p0_streak[case.id] += 1

    api_query = db.query(APICaseResult).filter(APICaseResult.run_id.in_(run_ids)) if run_ids else []
    api_results = api_query.all() if run_ids else []
    times = sorted(r.response_time_ms for r in api_results if r.response_time_ms is not None)
    avg_time = int(sum(times) / len(times)) if times else 0
    slow = [
        {"case_id": r.case_id, "elapsed_ms": r.response_time_ms}
        for r in sorted(api_results, key=lambda x: x.response_time_ms or 0, reverse=True)[:10]
    ]
    error_codes = Counter(str(r.response_status) for r in api_results if r.response_status and r.response_status >= 400)

    return {
        "pass_rate_trend": trend,
        "failure_top": [{"case": k, "count": v} for k, v in failures.most_common(10)],
        "priority_distribution": {
            k: {"total": v["total"], "passed": v["passed"],
                "pass_rate": round(v["passed"] / v["total"] * 100, 2) if v["total"] else 0.0}
            for k, v in sorted(priority.items())
        },
        "p0_continuous_failure": [{"case_id": k, "count": v} for k, v in p0_streak.items() if v >= 2],
        "api_perf": {
            "average_ms": avg_time,
            "max_ms": times[-1] if times else 0,
            "slow_apis": slow,
        },
        "error_status_distribution": dict(error_codes),
    }
