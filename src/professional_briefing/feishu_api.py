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


def _send_failed_result(chat_id: str, detail: str) -> FeishuSendResult:
    summary = ERROR_SPECS[ErrorCode.FEISHU_SEND_FAILED].message_template.format(detail=detail)
    return FeishuSendResult(
        ok=False,
        chat_id=chat_id,
        message_id=None,
        error_code=ErrorCode.FEISHU_SEND_FAILED,
        error_summary=summary,
    )


def _send_result_from_payload(payload: dict[str, Any], chat_id: str) -> FeishuSendResult:
    if payload.get("code") != 0:
        detail = str(payload.get("msg") or payload.get("code"))
        return _send_failed_result(chat_id, detail)
    data = payload.get("data") or {}
    return FeishuSendResult(
        ok=True,
        chat_id=chat_id,
        message_id=str(data.get("message_id") or ""),
        error_code=None,
        error_summary=None,
    )


def send_chat_message(
    client: httpx.Client,
    tenant_access_token: str,
    chat_id: str,
    msg_type: str,
    content: dict[str, Any],
) -> FeishuSendResult:
    url = "https://open.feishu.cn/open-apis/im/v1/messages"
    headers = {"Authorization": f"Bearer {tenant_access_token}"}
    body = {
        "receive_id": chat_id,
        "msg_type": msg_type,
        "content": json.dumps(content, ensure_ascii=False),
    }
    resp = client.post(
        url,
        params={"receive_id_type": "chat_id"},
        headers=headers,
        json=body,
        timeout=30,
    )

    if resp.status_code >= 400:
        return _send_failed_result(chat_id, _http_error_detail(resp))

    payload: dict[str, Any] = resp.json()
    return _send_result_from_payload(payload, chat_id)


def _upload_json_payload(resp: httpx.Response) -> tuple[dict[str, Any] | None, str | None]:
    if resp.status_code >= 400:
        return None, _http_error_detail(resp)
    try:
        payload: dict[str, Any] = resp.json()
    except Exception:
        return None, "上传响应非 JSON"
    return payload, None


def _image_key_from_upload_payload(payload: dict[str, Any]) -> tuple[str | None, str | None]:
    if payload.get("code") != 0:
        return None, str(payload.get("msg") or payload.get("code") or "上传失败")
    img_data = payload.get("data") or {}
    key = img_data.get("image_key")
    if not isinstance(key, str) or not key:
        return None, "响应缺少 image_key"
    return key, None


def upload_image_for_message(
    client: httpx.Client,
    tenant_access_token: str,
    image_bytes: bytes,
    filename: str,
) -> tuple[str | None, str | None]:
    url = "https://open.feishu.cn/open-apis/im/v1/images"
    headers = {"Authorization": f"Bearer {tenant_access_token}"}
    files = {"image": (filename, image_bytes, "application/octet-stream")}
    data = {"image_type": "message"}
    try:
        resp = client.post(url, headers=headers, files=files, data=data, timeout=60)
    except Exception as e:  # noqa: BLE001
        return None, f"上传请求失败: {e}"

    payload, err = _upload_json_payload(resp)
    if err or payload is None:
        return None, err

    return _image_key_from_upload_payload(payload)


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
    # content 必须是「表示 JSON 的字符串」，见
    # https://open.feishu.cn/document/server-docs/im-v1/message/create
    return send_chat_message(client, tenant_access_token, chat_id, "text", {"text": text})
