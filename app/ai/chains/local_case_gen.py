"""无模型密钥时的本地规则用例生成：产出可评审的草稿，不编造 AI 结论。"""
import re

from app.ai.parsers.schemas import CaseList, CaseStep, GeneratedCase


def from_text(text: str, project_name: str = "", limit: int = 10) -> CaseList:
    """按需求文本的句子/条目拆分成基础验证用例。"""
    raw = (text or "").strip()
    if not raw:
        return CaseList(cases=[])

    segments = [s.strip() for s in re.split(r"[\n\r;；。！!？?]+", raw) if len(s.strip()) >= 6]
    if not segments:
        segments = [raw[:120]]

    cases = []
    for index, segment in enumerate(segments[:limit], start=1):
        title = segment[:40] + ("…" if len(segment) > 40 else "")
        cases.append(GeneratedCase(
            case_name=f"需求验证 {index}：{title}",
            precondition="已登录系统并进入需求涉及的功能模块",
            steps=[
                CaseStep(step="打开系统，进入需求相关的功能页面"),
                CaseStep(step=f"按需求描述操作：{segment}"),
            ],
            expected="系统表现与需求描述一致，无报错、无异常数据",
            priority="P1",
            tags=["本地规则生成", "待复核"],
        ))
    return CaseList(cases=cases)
