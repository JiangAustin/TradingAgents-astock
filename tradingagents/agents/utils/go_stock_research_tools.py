from langchain_core.tools import tool
from typing import Annotated

from tradingagents.dataflows.interface import route_to_vendor


@tool
def get_company_announcements(
    ticker: Annotated[str, "A-stock code or ticker"],
    curr_date: Annotated[str, "Date in YYYY-MM-DD format, empty for today"] = "",
    look_back_days: Annotated[int, "Days to look back"] = 90,
    limit: Annotated[int, "Maximum rows to return"] = 20,
) -> str:
    """
    Retrieve listed-company announcements from Eastmoney.
    Useful for official disclosures, risk events, financial notices, and reduction plans.
    """
    return route_to_vendor("get_company_announcements", ticker, curr_date, look_back_days, limit)


@tool
def get_interactive_qa(
    ticker_or_keyword: Annotated[str, "A-stock code, stock name, or keyword"],
    curr_date: Annotated[str, "Date in YYYY-MM-DD format, empty for today"] = "",
    look_back_days: Annotated[int, "Days to look back"] = 90,
    limit: Annotated[int, "Maximum rows to return"] = 20,
) -> str:
    """
    Retrieve investor interactive Q&A from CNINFO.
    Useful for tracking what investors ask management and how listed companies respond.
    """
    return route_to_vendor("get_interactive_qa", ticker_or_keyword, curr_date, look_back_days, limit)


@tool
def get_stock_research_reports(
    ticker: Annotated[str, "A-stock code or ticker"],
    curr_date: Annotated[str, "Date in YYYY-MM-DD format, empty for today"] = "",
    look_back_days: Annotated[int, "Days to look back"] = 30,
    limit: Annotated[int, "Maximum rows to return"] = 10,
) -> str:
    """
    Retrieve sell-side stock research report metadata from Eastmoney.
    Useful for institution coverage, rating changes, and consensus context.
    """
    return route_to_vendor("get_stock_research_reports", ticker, curr_date, look_back_days, limit)


@tool
def get_industry_research_reports(
    industry_code: Annotated[str, "Industry or sector code, empty for all industries"] = "",
    curr_date: Annotated[str, "Date in YYYY-MM-DD format, empty for today"] = "",
    look_back_days: Annotated[int, "Days to look back"] = 30,
    limit: Annotated[int, "Maximum rows to return"] = 10,
) -> str:
    """
    Retrieve sell-side industry research report metadata from Eastmoney.
    Useful for sector-level consensus, industry cycle checks, and policy transmission analysis.
    """
    return route_to_vendor("get_industry_research_reports", industry_code, curr_date, look_back_days, limit)


@tool
def get_broker_opinions(
    curr_date: Annotated[str, "Date in YYYY-MM-DD format, empty for today"] = "",
    look_back_days: Annotated[int, "Days to look back"] = 7,
    limit: Annotated[int, "Maximum rows to return"] = 20,
) -> str:
    """
    Retrieve recent securities-company opinions from Eastmoney.
    Useful for market-wide institutional tone and active research topics.
    """
    return route_to_vendor("get_broker_opinions", curr_date, look_back_days, limit)


@tool
def get_hot_events(
    size: Annotated[int, "Maximum hot events to return"] = 20,
) -> str:
    """
    Retrieve market hot topics/events.
    Useful for theme heat, event-driven trading context, and sentiment-driven risk checks.
    """
    return route_to_vendor("get_hot_events", size)


@tool
def get_invest_calendar(
    year_month: Annotated[str, "Month in YYYY-MM format, empty for current month"] = "",
) -> str:
    """
    Retrieve investment calendar events such as earnings, shareholder meetings, and IPO events.
    Useful for forward-looking event-risk windows in DeepResearch.
    """
    return route_to_vendor("get_invest_calendar", year_month)