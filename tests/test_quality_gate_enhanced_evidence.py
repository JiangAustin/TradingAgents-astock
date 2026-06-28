from tradingagents.agents.quality_gate import _build_review_prompt, _hard_check_report


def _long_table_report(extra: str = "") -> str:
    body = "这是一个足够长的分析报告。" * 20
    table = "\n\n| 项目 | 结论 |\n|---|---|\n| 核心信号 | 正常 |\n"
    return body + extra + table


def test_hard_check_flags_missing_enhanced_evidence_for_news():
    grade, detail = _hard_check_report("news", _long_table_report("关键新闻时间线完整。"))
    assert grade == "B"
    assert "缺少增强证据" in detail
    assert "公告" in detail
    assert "研报" in detail


def test_hard_check_accepts_enhanced_evidence_terms():
    report = _long_table_report("公告、互动、研报、投资日历、热门事件均已交叉验证。")
    grade, detail = _hard_check_report("news", report)
    assert grade == "A"
    assert "完整" in detail


def test_review_prompt_mentions_enhanced_evidence_requirement():
    prompt = _build_review_prompt({"news_report": _long_table_report()}, "2026-06-28", "600519")
    assert "增强证据要求" in prompt
    assert "公告/互动/研报/热门事件/投资日历" in prompt