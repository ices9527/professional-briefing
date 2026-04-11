from __future__ import annotations

import httpx

from professional_briefing.document import BriefingDocument, BriefingMeta
from professional_briefing.feishu_rich import build_post_content, resolve_post_image_key


def _tiny_png() -> bytes:
    return (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00"
        b"\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xdb\x00\x00\x00\x00IEND\xaeB`\x82"
    )


def test_build_post_content_inserts_image_paragraph_first() -> None:
    meta = BriefingMeta(date="2026-04-10", timezone="Asia/Shanghai", version="v0")
    doc = BriefingDocument(
        meta=meta,
        title="标题",
        bullets=["要点一"],
        disclaimer="声明",
        issues=[],
    )
    payload = build_post_content(doc, "img_key_1")
    zh = payload["zh_cn"]
    assert zh["title"] == "标题"
    rows = zh["content"]
    assert rows[0] == [{"tag": "img", "image_key": "img_key_1"}]
    assert rows[1] == [{"tag": "text", "text": "要点一"}]
    assert rows[-1] == [{"tag": "text", "text": "声明"}]


def test_build_post_content_without_image() -> None:
    meta = BriefingMeta(date="2026-04-10", timezone="Asia/Shanghai", version="v0")
    doc = BriefingDocument(
        meta=meta,
        title="T",
        bullets=[],
        disclaimer="D",
        issues=[],
    )
    payload = build_post_content(doc, None)
    assert payload["zh_cn"]["content"][0] == [{"tag": "text", "text": "本期无要点"}]


def test_resolve_post_image_key_download_and_upload() -> None:
    png = _tiny_png()

    def handler(request: httpx.Request) -> httpx.Response:
        u = str(request.url)
        if u.startswith("https://cdn.example/p.png"):
            return httpx.Response(200, content=png)
        if "im/v1/images" in u:
            return httpx.Response(200, json={"code": 0, "data": {"image_key": "img_v2_x"}})
        return httpx.Response(404, text=u)

    transport = httpx.MockTransport(handler)
    with httpx.Client(transport=transport) as client:
        key, issues = resolve_post_image_key(client, "token", "https://cdn.example/p.png")
    assert key == "img_v2_x"
    assert not issues
