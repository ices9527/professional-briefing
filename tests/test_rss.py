from __future__ import annotations

import httpx

from professional_briefing.rss import fetch_rss_items, parse_rss_xml


def test_parse_rss_reads_enclosure() -> None:
    xml = """<?xml version='1.0'?>
    <rss><channel><title>Ch</title>
    <item>
      <title>T</title>
      <link>https://e/a</link>
      <enclosure url="https://img.example/x.png" type="image/png"/>
    </item>
    </channel></rss>"""
    items, _ch = parse_rss_xml(xml, default_source="S")
    assert len(items) == 1
    assert items[0].enclosure_url == "https://img.example/x.png"


def test_fetch_rss_decodes_gbk() -> None:
    xml = "<rss><channel><title>频道</title><item><title>标题</title>"
    xml += "<link>https://e/x</link></item></channel></rss>"
    raw = xml.encode("gbk")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=raw)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        items, err = fetch_rss_items(
            client,
            "https://rss.example/feed.xml",
            default_source="测试",
            timeout_s=5.0,
        )
    assert err is None
    assert len(items) == 1
    assert items[0].title == "标题"
