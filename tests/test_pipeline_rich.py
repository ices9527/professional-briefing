from __future__ import annotations

import json

import httpx

from professional_briefing.config import FeishuConfig
from professional_briefing.document import BriefingDocument, BriefingMeta
from professional_briefing.errors import ErrorCode
from professional_briefing.pipeline import send_feishu_rich_fanout


def test_rich_fanout_sends_post_payload() -> None:
    meta = BriefingMeta(date="2026-04-10", timezone="Asia/Shanghai", version="v0")
    doc = BriefingDocument(meta=meta, title="晨報", bullets=["一條"], disclaimer="聲明", issues=[])
    cfg = FeishuConfig(
        app_id="a",
        app_secret="s",
        chat_ids=["oc_one"],
        rate_limit_ms=0,
        fallback_image_url=None,
    )
    bodies: list[dict[str, object]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        u = str(request.url)
        if "auth/v3/tenant_access_token/internal" in u:
            return httpx.Response(
                200, json={"code": 0, "tenant_access_token": "tok", "expire": 1}
            )
        if "im/v1/messages" in u:
            bodies.append(json.loads(request.content.decode()))
            return httpx.Response(200, json={"code": 0, "data": {"message_id": "m1"}})
        return httpx.Response(404, text=u)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        summary = send_feishu_rich_fanout(cfg, doc, text="legacy", http_client=client)
    assert summary.sent == 1
    assert bodies[0]["msg_type"] == "post"
    inner = json.loads(str(bodies[0]["content"]))
    assert inner["zh_cn"]["title"] == "晨報"


def test_rich_fanout_falls_back_to_text_when_post_rejected() -> None:
    meta = BriefingMeta(date="2026-04-10", timezone="Asia/Shanghai", version="v0")
    doc = BriefingDocument(meta=meta, title="T", bullets=["b"], disclaimer="D", issues=[])
    cfg = FeishuConfig(
        app_id="a",
        app_secret="s",
        chat_ids=["oc_one"],
        rate_limit_ms=0,
        fallback_image_url=None,
    )

    def handler(request: httpx.Request) -> httpx.Response:
        u = str(request.url)
        if "auth/v3/tenant_access_token/internal" in u:
            return httpx.Response(
                200, json={"code": 0, "tenant_access_token": "tok", "expire": 1}
            )
        if "im/v1/messages" in u:
            body = json.loads(request.content.decode())
            if body.get("msg_type") == "post":
                return httpx.Response(200, json={"code": 1, "msg": "post_denied"})
            return httpx.Response(200, json={"code": 0, "data": {"message_id": "m2"}})
        return httpx.Response(404, text=u)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        summary = send_feishu_rich_fanout(cfg, doc, text="plain body", http_client=client)
    assert summary.sent == 1
    assert any(i.code == ErrorCode.FEISHU_RICH_FALLBACK.value for i in summary.issues)
