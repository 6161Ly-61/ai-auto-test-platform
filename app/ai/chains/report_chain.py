"""测试报告生成链：统计由调用方聚合，模型只负责组织语言。"""
from app.ai.chains.base import gateway
from app.ai.prompts.templates import REPORT_HUMAN, REPORT_SYSTEM, build_messages


def generate_report_markdown(context: dict) -> str:
    variables = {
        "project_name": context.get("project_name", ""),
        "env_name": context.get("env_name", ""),
        "scope_description": context.get("scope_description", ""),
        "summary_stats": context.get("summary_stats", ""),
        "failed_list": context.get("failed_list", ""),
        "api_perf": context.get("api_perf", ""),
        "failure_analysis": context.get("failure_analysis", ""),
    }
    messages = build_messages(REPORT_SYSTEM, REPORT_HUMAN)
    response = gateway.invoke("report_gen", messages, variables)
    text = response.text.strip()
    if text.startswith("```markdown"):
        text = text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    return text
