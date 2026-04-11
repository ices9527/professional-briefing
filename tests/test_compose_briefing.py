from __future__ import annotations

from dataclasses import replace

import httpx

from professional_briefing.compose_briefing import build_briefing_document_dict
from professional_briefing.config import ComposeConfig


def _rss_sample() -> bytes:
    xml = """<?xml version='1.0' encoding='utf-8'?>
    <rss><channel><title>新华网财经</title>
    <item><title>国内A</title><link>https://news.example/domestic-a</link></item>
    <item><title>国内B</title><link>https://news.example/domestic-b</link></item>
    </channel></rss>"""
    return xml.encode("utf-8")


def _base_config() -> ComposeConfig:
    return ComposeConfig(
        alphavantage_api_key="k",
        llm_base_url="https://llm.example/v1",
        llm_api_key="lk",
        llm_model="m",
        international_limit=10,
        domestic_max_bullets=10,
        domestic_feeds=(
            ("http://www.xinhuanet.com/fortune/news_fortune.xml", "新华网"),
            ("http://www.xinhuanet.com/politics/news_politics.xml", "新华网"),
        ),
        av_topics="economy_macro",
        http_timeout_s=5.0,
        llm_timeout_s=5.0,
    )


def test_compose_merges_domestic_and_international() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        u = str(request.url)
        if "xinhuanet.com" in u:
            return httpx.Response(200, content=_rss_sample())
        if "alphavantage.co" in u:
            return httpx.Response(
                200,
                json={
                    "feed": [
                        {"title": "US stocks rise", "url": "https://int.example/1"},
                    ]
                },
            )
        if "chat/completions" in u:
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "美股上涨"}}]},
            )
        return httpx.Response(404, text=u)

    transport = httpx.MockTransport(handler)
    cfg = _base_config()
    with httpx.Client(transport=transport) as client:
        doc, _sc = build_briefing_document_dict(client, cfg)
    assert doc["meta"]["timezone"] == "Asia/Shanghai"
    assert any("【国内】国内A" in b for b in doc["bullets"])
    assert any("【国际】美股上涨" in b and "https://int.example/1" in b for b in doc["bullets"])


def test_compose_skips_international_when_llm_fails() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        u = str(request.url)
        if "xinhuanet.com" in u:
            return httpx.Response(200, content=_rss_sample())
        if "alphavantage.co" in u:
            return httpx.Response(
                200,
                json={"feed": [{"title": "US stocks rise", "url": "https://int.example/1"}]},
            )
        if "chat/completions" in u:
            return httpx.Response(400, json={"error": "bad"})
        return httpx.Response(404, text=u)

    transport = httpx.MockTransport(handler)
    cfg = _base_config()
    with httpx.Client(transport=transport) as client:
        doc, _sc = build_briefing_document_dict(client, cfg)
    assert not any("【国际】" in b for b in doc["bullets"])
    assert any(i.get("code") == "LLM_TRANSLATE_SKIPPED" for i in doc["issues"])


def test_compose_domestic_max_bullets() -> None:
    xml = """<?xml version='1.0' encoding='utf-8'?>
    <rss><channel><title>新华网</title>
    <item><title>a1</title><link>https://e/1</link></item>
    <item><title>a2</title><link>https://e/2</link></item>
    <item><title>a3</title><link>https://e/3</link></item>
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

    transport = httpx.MockTransport(handler)
    cfg = replace(_base_config(), domestic_max_bullets=2)
    with httpx.Client(transport=transport) as client:
        doc, _sc = build_briefing_document_dict(client, cfg)
    dom = [b for b in doc["bullets"] if b.startswith("【国内】")]
    assert len(dom) == 2


def test_compose_sidecar_fills_https_enclosure() -> None:
    xml = """<?xml version='1.0' encoding='utf-8'?>
    <rss><channel><title>新华网</title>
    <item><title>图讯</title><link>https://news.example/a</link>
    <enclosure url="https://img.example/h.png" type="image/png"/></item>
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

    transport = httpx.MockTransport(handler)
    cfg = _base_config()
    with httpx.Client(transport=transport) as client:
        _doc, sc = build_briefing_document_dict(client, cfg)
    assert sc["featured_image_url"] == "https://img.example/h.png"
    assert sc["featured_image_source"] == "rss_enclosure"
    assert sc["schema"] == "briefing-sidecar.v0"


def test_compose_dedupes_domestic_urls() -> None:
    xml = """<?xml version='1.0' encoding='utf-8'?>
    <rss><channel><title>X</title>
    <item><title>t</title><link>https://e/same</link></item>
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

    transport = httpx.MockTransport(handler)
    cfg = _base_config()
    with httpx.Client(transport=transport) as client:
        doc, _sc = build_briefing_document_dict(client, cfg)
    dom = [b for b in doc["bullets"] if "https://e/same" in b]
    assert len(dom) == 1
