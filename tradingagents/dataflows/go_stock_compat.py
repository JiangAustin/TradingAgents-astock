"""Python-native replicas of selected go-stock data interfaces.

These functions intentionally return markdown strings so they can be consumed
directly by DeepResearch agents while keeping TradingAgents independent from
the go-stock runtime.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
import json
import re
import time

import requests

from .a_stock import _UA, _em_get, _em_post, _normalize_ticker

logger = logging.getLogger(__name__)


def _fmt(value) -> str:
    if value is None:
        return ""
    text = str(value).replace("\n", " ").replace("|", "/").strip()
    return text


def _pick(row: dict, *keys: str) -> str:
    for key in keys:
        value = row.get(key)
        if value not in (None, ""):
            return _fmt(value)
    return ""


def _markdown_table(title: str, headers: list[str], rows: list[list]) -> str:
    if not rows:
        return f"### {title}\n\n暂无数据"
    lines = [f"### {title}", "", "| " + " | ".join(headers) + " |"]
    lines.append("|" + "|".join(["---"] * len(headers)) + "|")
    for row in rows:
        lines.append("| " + " | ".join(_fmt(v) for v in row) + " |")
    return "\n".join(lines)


def _safe_json(resp) -> dict:
    try:
        return resp.json()
    except Exception as exc:
        logger.warning("response json decode failed: %s", exc)
        return {}


def _safe_jsonp(text: str, callback: str = "data") -> dict:
    match = re.search(rf"{re.escape(callback)}\((.*)\)\s*;?\s*$", text, re.S)
    if not match:
        return {}
    try:
        return json.loads(match.group(1))
    except Exception as exc:
        logger.warning("jsonp decode failed: %s", exc)
        return {}


def _date_window(curr_date: str = "", look_back_days: int = 30) -> tuple[str, str]:
    end = datetime.strptime(curr_date, "%Y-%m-%d") if curr_date else datetime.now()
    start = end - timedelta(days=look_back_days)
    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")


def get_company_announcements(
    ticker: str,
    curr_date: str = "",
    look_back_days: int = 90,
    limit: int = 20,
) -> str:
    """Fetch company announcements from Eastmoney, inspired by go-stock StockNotice."""
    code = _normalize_ticker(ticker)
    url = "https://np-anotice-stock.eastmoney.com/api/security/ann"
    params = {
        "page_size": str(max(limit, 1)),
        "page_index": "1",
        "ann_type": "SHA,CYB,SZA,BJA,INV",
        "client_source": "web",
        "f_node": "0",
        "stock_list": code,
    }
    headers = {
        "Referer": "https://data.eastmoney.com/notices/hsa/5.html",
        "User-Agent": _UA,
    }
    try:
        data = _safe_json(_em_get(url, params=params, headers=headers, timeout=15))
        items = data.get("data", {}).get("list", []) or []
    except Exception as exc:
        return f"### 个股公告\n\n公告数据获取失败: {type(exc).__name__}: {exc}"

    start, end = _date_window(curr_date, look_back_days)
    rows = []
    for item in items:
        notice_time = _pick(item, "notice_time", "noticeTime", "display_time")
        if notice_time:
            notice_day = notice_time[:10]
            if notice_day and (notice_day < start or notice_day > end):
                continue
        rows.append([
            notice_time,
            _pick(item, "title", "notice_title"),
            _pick(item, "secu_code", "security_code", "code"),
            _pick(item, "column_name", "ann_type", "category"),
        ])
        if len(rows) >= limit:
            break
    return _markdown_table(f"{code} 个股公告（{start} 至 {end}）", ["公告时间", "公告标题", "股票代码", "类别"], rows)


def get_interactive_qa(
    ticker_or_keyword: str,
    curr_date: str = "",
    look_back_days: int = 90,
    limit: int = 20,
) -> str:
    """Fetch CNINFO investor interactive Q&A, inspired by go-stock InteractiveAnswer."""
    keyword = ticker_or_keyword.strip()
    url = f"https://irm.cninfo.com.cn/newircs/index/search?_t={int(time.time())}"
    headers = {
        "Host": "irm.cninfo.com.cn",
        "Origin": "https://irm.cninfo.com.cn",
        "Referer": "https://irm.cninfo.com.cn/views/interactiveAnswer",
        "handleError": "true",
        "User-Agent": _UA,
    }
    form = {
        "pageNo": "1",
        "pageSize": str(max(limit, 1)),
        "searchTypes": "11",
        "highLight": "true",
        "keyWord": keyword,
    }
    try:
        resp = requests.post(url, data=form, headers=headers, timeout=10)
        data = _safe_json(resp)
        items = data.get("results") or data.get("data", {}).get("results") or []
    except Exception as exc:
        return f"### 投资者互动问答\n\n互动问答数据获取失败: {type(exc).__name__}: {exc}"

    start, end = _date_window(curr_date, look_back_days)
    rows = []
    for item in items:
        question_time = _pick(item, "pubDate", "questionTime", "question_time", "date")
        if question_time:
            day = question_time[:10]
            if day and (day < start or day > end):
                continue
        rows.append([
            question_time,
            _pick(item, "secCode", "stockCode", "code"),
            _pick(item, "secName", "stockName", "name"),
            _pick(item, "mainContent", "question", "content")[:160],
            _pick(item, "attachedContent", "answer", "reply")[:160],
        ])
        if len(rows) >= limit:
            break
    return _markdown_table(f"{keyword} 投资者互动问答（{start} 至 {end}）", ["时间", "代码", "名称", "问题", "回复"], rows)


def get_stock_research_reports(
    ticker: str,
    curr_date: str = "",
    look_back_days: int = 30,
    limit: int = 10,
) -> str:
    """Fetch Eastmoney stock research report list, inspired by go-stock StockResearchReport."""
    code = _normalize_ticker(ticker)
    start, end = _date_window(curr_date, look_back_days)
    url = "https://reportapi.eastmoney.com/report/list2"
    headers = {
        "Host": "reportapi.eastmoney.com",
        "Origin": "https://data.eastmoney.com",
        "Referer": "https://data.eastmoney.com/report/stock.jshtml",
        "User-Agent": _UA,
        "Content-Type": "application/json",
    }
    body = {
        "code": code,
        "industryCode": "*",
        "beginTime": start,
        "endTime": end,
        "pageNo": 1,
        "pageSize": max(limit, 1),
        "p": 1,
        "pageNum": 1,
        "pageNumber": 1,
    }
    try:
        data = _safe_json(_em_post(url, json=body, headers=headers, timeout=15))
        items = data.get("data") or []
    except Exception as exc:
        return f"### 个股研报\n\n研报数据获取失败: {type(exc).__name__}: {exc}"

    rows = []
    for item in items[:limit]:
        rows.append([
            _pick(item, "publishDate", "datetime", "date")[:10],
            _pick(item, "title"),
            _pick(item, "orgSName", "orgName"),
            _pick(item, "emRatingName", "rating", "ratingName"),
            _pick(item, "predictNextTwoYearEps", "predictThisYearEps", "eps"),
        ])
    return _markdown_table(f"{code} 个股研报（{start} 至 {end}）", ["日期", "标题", "机构", "评级", "EPS/预测"], rows)


def get_industry_research_reports(
    industry_code: str = "",
    curr_date: str = "",
    look_back_days: int = 30,
    limit: int = 10,
) -> str:
    """Fetch Eastmoney industry research report list, inspired by go-stock IndustryResearchReport."""
    start, end = _date_window(curr_date, look_back_days)
    url = "https://reportapi.eastmoney.com/report/list"
    headers = {
        "Host": "reportapi.eastmoney.com",
        "Origin": "https://data.eastmoney.com",
        "Referer": "https://data.eastmoney.com/report/stock.jshtml",
        "User-Agent": _UA,
        "Content-Type": "application/json",
    }
    params = {
        "industry": "*",
        "industryCode": industry_code.strip(),
        "beginTime": start,
        "endTime": end,
        "pageNo": "1",
        "pageSize": str(max(limit, 1)),
        "p": "1",
        "pageNum": "1",
        "pageNumber": "1",
        "qType": "1",
    }
    try:
        data = _safe_json(_em_get(url, params=params, headers=headers, timeout=15))
        items = data.get("data") or []
    except Exception as exc:
        return f"### 行业研报\n\n行业研报数据获取失败: {type(exc).__name__}: {exc}"

    rows = []
    for item in items[:limit]:
        rows.append([
            _pick(item, "publishDate", "datetime", "date")[:10],
            _pick(item, "title"),
            _pick(item, "industryName", "industry"),
            _pick(item, "orgSName", "orgName"),
            _pick(item, "author", "researcher"),
        ])
    label = industry_code.strip() or "全行业"
    return _markdown_table(f"{label} 行业研报（{start} 至 {end}）", ["日期", "标题", "行业", "机构", "作者"], rows)


def get_broker_opinions(
    curr_date: str = "",
    look_back_days: int = 7,
    limit: int = 20,
) -> str:
    """Fetch Eastmoney broker opinion list, inspired by go-stock GetSecuritiesCompanyOpinion."""
    start, end = _date_window(curr_date, look_back_days)
    url = "https://reportapi.eastmoney.com/report/jg"
    params = {
        "cb": "data",
        "pageSize": str(max(limit, 1)),
        "beginTime": start,
        "endTime": end,
        "pageNo": "1",
        "fields": "",
        "qType": "4",
        "orgCode": "",
        "author": "",
        "p": "1",
        "pageNum": "1",
        "pageNumber": "1",
        "_": str(int(time.time())),
    }
    headers = {"Host": "reportapi.eastmoney.com", "User-Agent": _UA}
    try:
        resp = _em_get(url, params=params, headers=headers, timeout=15)
        data = _safe_jsonp(resp.text, "data")
        items = data.get("data") or []
    except Exception as exc:
        return f"### 券商观点\n\n券商观点数据获取失败: {type(exc).__name__}: {exc}"

    rows = []
    for item in items[:limit]:
        rows.append([
            _pick(item, "publishDate", "datetime", "date")[:10],
            _pick(item, "title"),
            _pick(item, "orgSName", "orgName"),
            _pick(item, "author"),
            _pick(item, "infoCode"),
        ])
    return _markdown_table(f"券商观点（{start} 至 {end}）", ["日期", "标题", "机构", "作者", "InfoCode"], rows)


def get_hot_events(size: int = 20) -> str:
    """Fetch hot topics/events from Xueqiu, inspired by go-stock HotEvent."""
    url = "https://xueqiu.com/hot_event/list.json"
    headers = {
        "Host": "xueqiu.com",
        "Referer": "https://xueqiu.com/",
        "User-Agent": _UA,
    }
    try:
        data = _safe_json(requests.get(url, params={"count": max(size, 1)}, headers=headers, timeout=15))
        items = data.get("list") or []
    except Exception as exc:
        return f"### 热门事件\n\n热门事件数据获取失败: {type(exc).__name__}: {exc}"

    rows = []
    for idx, item in enumerate(items[:size], start=1):
        rows.append([
            idx,
            _pick(item, "tag", "name"),
            _pick(item, "content", "title")[:180],
            _pick(item, "hot", "score", "view_count"),
        ])
    return _markdown_table("雪球热门事件", ["排名", "标签", "内容", "热度"], rows)


def get_invest_calendar(year_month: str = "") -> str:
    """Fetch investment calendar, inspired by go-stock InvestCalendar."""
    if not year_month:
        year_month = datetime.now().strftime("%Y-%m")
    url = "https://app.jiuyangongshe.com/jystock-app/api/v1/timeline/list"
    headers = {
        "Host": "app.jiuyangongshe.com",
        "Origin": "https://www.jiuyangongshe.com",
        "Referer": "https://www.jiuyangongshe.com/",
        "User-Agent": _UA,
        "Content-Type": "application/json",
        "token": "1cc6380a05c652b922b3d85124c85473",
        "platform": "3",
        "timestamp": str(int(time.time() * 1000)),
    }
    try:
        resp = requests.post(url, json={"date": year_month, "grade": "0"}, headers=headers, timeout=15)
        data = _safe_json(resp)
        items = data.get("data") or []
    except Exception as exc:
        return f"### 投资日历\n\n投资日历数据获取失败: {type(exc).__name__}: {exc}"

    rows = []
    for item in items[:80]:
        stock = item.get("stock") if isinstance(item.get("stock"), dict) else {}
        rows.append([
            _pick(item, "date", "time"),
            _pick(item, "type", "eventType", "category"),
            _pick(stock, "code"),
            _pick(stock, "name"),
            _pick(item, "title", "content")[:180],
        ])
    return _markdown_table(f"{year_month} 投资日历", ["日期", "事件类型", "股票代码", "股票名称", "事件标题"], rows)