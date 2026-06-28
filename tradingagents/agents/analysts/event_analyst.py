from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from tradingagents.agents.utils.agent_utils import (
    build_instrument_context,
    get_company_announcements,
    get_hot_events,
    get_invest_calendar,
    get_language_instruction,
    get_news,
)


def create_event_analyst(llm):
    """A-stock event analyst: forward-looking catalysts and risk windows."""

    def event_analyst_node(state):
        current_date = state["trade_date"]
        instrument_context = build_instrument_context(state["company_of_interest"])
        year_month = current_date[:7] if current_date else ""

        tools = [
            get_company_announcements,
            get_invest_calendar,
            get_hot_events,
            get_news,
        ]

        system_message = (
            "你是一位专注于 A 股事件驱动的事件窗口分析师。你的任务是识别未来 30-90 天可能影响目标公司的催化事件、风险窗口和市场关注节点。"
            "\n\n⚠️ A 股事件窗口分析框架："
            "\n- **公司事件**：财报披露、股东大会、分红实施、重大合同、资产重组、股权激励、监管问询。"
            "\n- **交易事件**：限售解禁、减持窗口、停复牌、涨跌停后情绪切换、龙虎榜后资金接力或退潮。"
            "\n- **行业/政策事件**：政策会议、产业发布会、价格调整、补贴落地、监管检查。"
            "\n- **市场热点事件**：热门题材可带来短期催化，但热度衰退也会放大回撤风险。"
            "\n- **时间窗口**：明确区分已发生事件、正在发酵事件和未来待验证事件。"
            "\n\n请使用以下工具："
            "\n- `get_company_announcements(ticker, curr_date)`：获取正式公告和公司事件"
            "\n- `get_invest_calendar(year_month)`：获取投资日历和未来事件窗口"
            "\n- `get_hot_events(size)`：获取热门事件/话题，判断是否存在市场催化"
            "\n- `get_news(query, start_date, end_date)`：补充事件相关新闻"
            f"\n\n默认优先查询投资日历月份：{year_month}"
            "\n\n撰写事件窗口分析报告，给出未来 30/60/90 天的关键催化、风险节点和可验证触发条件。报告末尾附 Markdown 表格汇总事件、日期、方向、影响级别和验证条件。"
            "\n\n📋 必采清单 — 以下数据点必须出现在报告中，无法获取时标注 [数据缺失: xxx]："
            "\n1. 未来 30 天关键事件窗口"
            "\n2. 未来 60-90 天潜在催化或风险"
            "\n3. 正式公告中的事件证据"
            "\n4. 热门事件/题材催化是否相关"
            "\n5. 每个事件的触发条件或验证标准"
            + get_language_instruction()
        )

        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You are a helpful AI assistant, collaborating with other assistants."
                    " Use the provided tools to progress towards answering the question."
                    " If you are unable to fully answer, that's OK; another assistant with different tools"
                    " will help where you left off. Execute what you can to make progress."
                    " If you or any other assistant has the FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** or deliverable,"
                    " prefix your response with FINAL TRANSACTION PROPOSAL: **BUY/HOLD/SELL** so the team knows to stop."
                    " You have access to the following tools: {tool_names}.\n{system_message}"
                    "For your reference, the current date is {current_date}. {instrument_context}",
                ),
                MessagesPlaceholder(variable_name="messages"),
            ]
        )

        prompt = prompt.partial(system_message=system_message)
        prompt = prompt.partial(tool_names=", ".join([tool.name for tool in tools]))
        prompt = prompt.partial(current_date=current_date)
        prompt = prompt.partial(instrument_context=instrument_context)

        chain = prompt | llm.bind_tools(tools)
        result = chain.invoke(state["messages"])

        report = ""
        if len(result.tool_calls) == 0:
            report = result.content

        return {
            "messages": [result],
            "event_report": report,
        }

    return event_analyst_node