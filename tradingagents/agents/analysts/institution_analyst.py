from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from tradingagents.agents.utils.agent_utils import (
    build_instrument_context,
    get_broker_opinions,
    get_industry_research_reports,
    get_language_instruction,
    get_profit_forecast,
    get_stock_research_reports,
)


def create_institution_analyst(llm):
    """A-stock institution analyst: sell-side coverage, consensus, and institutional tone."""

    def institution_analyst_node(state):
        current_date = state["trade_date"]
        instrument_context = build_instrument_context(state["company_of_interest"])

        tools = [
            get_profit_forecast,
            get_stock_research_reports,
            get_industry_research_reports,
            get_broker_opinions,
        ]

        system_message = (
            "你是一位专注于 A 股市场的机构观点分析师。你的任务是汇总券商研报、行业研报、机构一致预期和近期券商观点，判断机构资金与卖方研究对目标公司的共识、分歧和预期变化。"
            "\n\n⚠️ A 股机构观点分析框架："
            "\n- **一致预期质量**：覆盖机构数越多，EPS/评级共识越有参考价值；覆盖机构少时需降低置信度。"
            "\n- **评级变化方向**：上调评级/目标价通常代表预期改善，下调则提示盈利或估值压力。"
            "\n- **行业研报映射**：行业景气度、政策周期和产业链价格变化会领先反映到个股盈利预期。"
            "\n- **券商观点热度**：近期机构集中讨论的主题可作为资金关注度和预期差来源。"
            "\n- **卖方偏乐观偏差**：券商研报天然偏正面，必须与财务数据、公告和资金流交叉验证。"
            "\n\n请使用以下工具："
            "\n- `get_profit_forecast(ticker)`：获取机构一致预期 EPS、前向 PE、PEG 等"
            "\n- `get_stock_research_reports(ticker, curr_date)`：获取个股研报、评级和盈利预测变化"
            "\n- `get_industry_research_reports(industry_code, curr_date)`：获取行业研报，判断行业景气与政策逻辑"
            "\n- `get_broker_opinions(curr_date)`：获取近期券商观点和机构关注主题"
            "\n\n撰写机构观点分析报告，明确机构共识方向（看多/中性/谨慎/分歧加大）、关键分歧点和对最终投资评级的影响。报告末尾附 Markdown 表格汇总研报、评级、预测和机构观点。"
            "\n\n📋 必采清单 — 以下数据点必须出现在报告中，无法获取时标注 [数据缺失: xxx]："
            "\n1. 机构一致预期 EPS / 前向 PE / PEG"
            "\n2. 最近个股研报标题、机构和评级变化"
            "\n3. 行业研报对行业景气度的判断"
            "\n4. 近期券商观点的高频主题"
            "\n5. 机构共识方向与分歧点"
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
            "institution_report": report,
        }

    return institution_analyst_node