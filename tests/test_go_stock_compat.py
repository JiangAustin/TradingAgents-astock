from tradingagents.dataflows import go_stock_compat as compat


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


def test_company_announcements_formats_eastmoney_payload(monkeypatch):
    def fake_em_get(url, params=None, headers=None, timeout=15, **kwargs):
        assert "np-anotice-stock.eastmoney.com" in url
        assert params["stock_list"] == "600519"
        return FakeResponse({
            "data": {
                "list": [
                    {
                        "notice_time": "2026-06-20 18:00:00",
                        "title": "年度权益分派实施公告",
                        "secu_code": "600519",
                        "column_name": "分红派息",
                    }
                ]
            }
        })

    monkeypatch.setattr(compat, "_em_get", fake_em_get)
    md = compat.get_company_announcements("600519.SH", "2026-06-28", 30, 5)
    assert "600519 个股公告" in md
    assert "年度权益分派实施公告" in md
    assert "分红派息" in md


def test_stock_research_reports_formats_reportapi_payload(monkeypatch):
    def fake_em_post(url, json=None, headers=None, timeout=15, **kwargs):
        assert "reportapi.eastmoney.com" in url
        assert json["code"] == "600519"
        return FakeResponse({
            "data": [
                {
                    "publishDate": "2026-06-18 00:00:00",
                    "title": "业绩稳健增长点评",
                    "orgSName": "示例证券",
                    "emRatingName": "买入",
                    "predictThisYearEps": "10.25",
                }
            ]
        })

    monkeypatch.setattr(compat, "_em_post", fake_em_post)
    md = compat.get_stock_research_reports("sh600519", "2026-06-28", 30, 5)
    assert "600519 个股研报" in md
    assert "业绩稳健增长点评" in md
    assert "示例证券" in md
    assert "买入" in md


def test_industry_research_reports_formats_reportapi_payload(monkeypatch):
    def fake_em_get(url, params=None, headers=None, timeout=15, **kwargs):
        assert "reportapi.eastmoney.com" in url
        assert params["industryCode"] == "BK0420"
        return FakeResponse({
            "data": [
                {
                    "publishDate": "2026-06-12 00:00:00",
                    "title": "白酒行业景气跟踪",
                    "industryName": "白酒",
                    "orgSName": "示例证券",
                    "author": "研究员A",
                }
            ]
        })

    monkeypatch.setattr(compat, "_em_get", fake_em_get)
    md = compat.get_industry_research_reports("BK0420", "2026-06-28", 30, 5)
    assert "BK0420 行业研报" in md
    assert "白酒行业景气跟踪" in md
    assert "研究员A" in md


def test_broker_opinions_formats_jsonp_payload(monkeypatch):
    class JsonpResponse:
        text = 'data({"data":[{"publishDate":"2026-06-13 00:00:00","title":"关注消费复苏","orgSName":"示例证券","author":"研究员B","infoCode":"ABC123"}]})'

    def fake_em_get(url, params=None, headers=None, timeout=15, **kwargs):
        assert "reportapi.eastmoney.com" in url
        assert params["cb"] == "data"
        return JsonpResponse()

    monkeypatch.setattr(compat, "_em_get", fake_em_get)
    md = compat.get_broker_opinions("2026-06-28", 30, 5)
    assert "券商观点" in md
    assert "关注消费复苏" in md
    assert "ABC123" in md


def test_interactive_qa_formats_cninfo_payload(monkeypatch):
    def fake_post(url, data=None, headers=None, timeout=10, **kwargs):
        assert "irm.cninfo.com.cn" in url
        assert data["keyWord"] == "茅台"
        return FakeResponse({
            "results": [
                {
                    "pubDate": "2026-06-10 10:00:00",
                    "secCode": "600519",
                    "secName": "贵州茅台",
                    "mainContent": "公司渠道库存情况如何？",
                    "attachedContent": "公司经营稳健。",
                }
            ]
        })

    monkeypatch.setattr(compat.requests, "post", fake_post)
    md = compat.get_interactive_qa("茅台", "2026-06-28", 30, 5)
    assert "投资者互动问答" in md
    assert "公司渠道库存情况如何" in md
    assert "公司经营稳健" in md


def test_hot_events_formats_xueqiu_payload(monkeypatch):
    def fake_get(url, params=None, headers=None, timeout=15, **kwargs):
        assert "xueqiu.com" in url
        assert params["count"] == 3
        return FakeResponse({"list": [{"tag": "机器人", "content": "机器人板块走强", "hot": 12345}]})

    monkeypatch.setattr(compat.requests, "get", fake_get)
    md = compat.get_hot_events(3)
    assert "雪球热门事件" in md
    assert "机器人板块走强" in md


def test_invest_calendar_formats_timeline_payload(monkeypatch):
    def fake_post(url, json=None, headers=None, timeout=15, **kwargs):
        assert "jiuyangongshe.com" in url
        assert json["date"] == "2026-06"
        return FakeResponse({
            "data": [
                {
                    "date": "2026-06-28",
                    "type": "股东大会",
                    "stock": {"code": "600519", "name": "贵州茅台"},
                    "title": "召开年度股东大会",
                }
            ]
        })

    monkeypatch.setattr(compat.requests, "post", fake_post)
    md = compat.get_invest_calendar("2026-06")
    assert "2026-06 投资日历" in md
    assert "召开年度股东大会" in md