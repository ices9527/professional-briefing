from __future__ import annotations

import re

import httpx

from professional_briefing.compose_briefing import build_briefing_document_dict
from professional_briefing.config import ComposeConfig


def test_compose_bullets_not_ticker_table_style() -> None:
    """US-E2-08：默认 compose 不产生「多标的行情快照」式条目（简单启发式）。"""
    xml = """<?xml version='1.0' encoding='utf-8'?>
    <rss><channel><title>新华网</title>
    <item><title>宏观动态</title><link>https://e/1</link></item>
    </channel></rss>"""

    def handler(request: httpx.Request) -> httpx.Response:
        u = str(request.url)
        if "xinhuanet.com" in u:
            return httpx.Response(200, content=xml.encode("utf-8"))
        if "alphavantage.co" in u:
            return httpx.Response(200, json={"feed": []})
        if "chat/completions" in u:
            return httpx.Response(200, json={"choices": [{"message": {"content": "x"}}]})
        return httpx.Response(404, text=u)

    cfg = ComposeConfig(
        alphavantage_api_key="k",
        llm_base_url="https://llm.example/v1",
        llm_api_key="lk",
        llm_model="m",
        international_limit=10,
        domestic_max_bullets=10,
        domestic_feeds=(("http://www.xinhuanet.com/fortune/news_fortune.xml", "新华网"),),
        av_topics="economy_macro",
        http_timeout_s=5.0,
        llm_timeout_s=5.0,
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        doc, _sc = build_briefing_document_dict(client, cfg)
    joined = "\n".join(doc["bullets"])
    assert not re.search(r"涨跌幅|最新价|多标的", joined)
