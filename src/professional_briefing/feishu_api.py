from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import httpx

from professional_briefing.errors import ERROR_SPECS, ErrorCode


@dataclass(frozen=True, slots=True)
class FeishuToken:
    tenant_access_token: str
    expire: int


@dataclass(frozen=True, slots=True)
class FeishuSendResult:
    ok: bool
    chat_id: str
    message_id: str | None
    error_code: ErrorCode | None
    error_summary: str | None


def _http_error_detail(resp: httpx.Response) -> str:
    detail = f"HTTP {resp.status_code}"
    try:
        p: Any = resp.json()
        if isinstance(p, dict):
            extra = p.get("msg") or p.get("message") or p.get("error")
            if extra is not None:
                return f"{detail}: {extra}"
    except Exception:  # noqa: BLE001
        pass
    return detail


def _raise_for_feishu(resp: httpx.Response) -> None:
    if resp.status_code < 400:
        return
    try:
        payload = resp.json()
    except Exception:  # noqa: BLE001
        resp.raise_for_status()
        return
    raise RuntimeError(f"feishu_http_{resp.status_code}: {json.dumps(payload, ensure_ascii=False)}")


def get_tenant_token(client: httpx.Client, app_id: str, app_secret: str) -> FeishuToken:
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    resp = client.post(url, json={"app_id": app_id, "app_secret": app_secret}, timeout=30)
    _raise_for_feishu(resp)
    payload = resp.json()
    if payload.get("code") != 0:
        raise RuntimeError(f"feishu_auth_failed: {payload}")
    return FeishuToken(
        tenant_access_token=str(payload["tenant_access_token"]),
        expire=int(payload.get("expire", 0)),
    )


def send_text_to_chat(
    client: httpx.Client,
    tenant_access_token: str,
    chat_id: str,
    text: str,
) -> FeishuSendResult:
    url = "https://open.feishu.cn/open-apis/im/v1/messages"
    headers = {"Authorization": f"Bearer {tenant_access_token}"}
    # content 必须是「表示 JSON 的字符串」，见
    # https://open.feishu.cn/document/server-docs/im-v1/message/create
    body = {
        "receive_id": chat_id,
        "msg_type": "text",
        "content": json.dumps({"text": text}, ensure_ascii=False),
    }
    resp = client.post(
        url,
        params={"receive_id_type": "chat_id"},
        headers=headers,
        json=body,
        timeout=30,
    )

    if resp.status_code >= 400:
        summary = ERROR_SPECS[ErrorCode.FEISHU_SEND_FAILED].message_template.format(
            detail=_http_error_detail(resp)
        )
        return FeishuSendResult(
            ok=False,
            chat_id=chat_id,
            message_id=None,
            error_code=ErrorCode.FEISHU_SEND_FAILED,
            error_summary=summary,
        )

    payload: dict[str, Any] = resp.json()
    if payload.get("code") != 0:
        summary = ERROR_SPECS[ErrorCode.FEISHU_SEND_FAILED].message_template.format(
            detail=str(payload.get("msg") or payload.get("code"))
        )
        return FeishuSendResult(
            ok=False,
            chat_id=chat_id,
            message_id=None,
            error_code=ErrorCode.FEISHU_SEND_FAILED,
            error_summary=summary,
        )

    data = payload.get("data") or {}
    return FeishuSendResult(
        ok=True,
        chat_id=chat_id,
        message_id=str(data.get("message_id") or ""),
        error_code=None,
        error_summary=None,
    )
