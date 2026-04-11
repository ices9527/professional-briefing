from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import httpx

from professional_briefing.document import BriefingDocument, BriefingIssue
from professional_briefing.errors import ErrorCode
from professional_briefing.feishu_api import upload_image_for_message


def guess_image_filename(url: str) -> str:
    path = urlparse(url.strip()).path or ""
    name = path.rsplit("/", 1)[-1].strip() or "image"
    if "." not in name:
        name = f"{name}.jpg"
    return name[:120]


def is_https_url(url: str) -> bool:
    return url.strip().lower().startswith("https://")


def fetch_https_image(
    client: httpx.Client,
    url: str,
    *,
    timeout_s: float = 30.0,
    max_bytes: int = 10 * 1024 * 1024,
) -> tuple[bytes | None, str | None]:
    if not is_https_url(url):
        return None, "配图 URL 须为 HTTPS"
    try:
        resp = client.get(url, timeout=timeout_s, follow_redirects=True)
    except Exception as e:  # noqa: BLE001
        return None, f"配图下载失败: {e}"
    if resp.status_code >= 400:
        return None, f"配图 HTTP {resp.status_code}"
    body = resp.content
    if len(body) == 0:
        return None, "配图为空文件"
    if len(body) > max_bytes:
        return None, "配图超过 10MB 上限"
    return body, None


def build_post_content(doc: BriefingDocument, image_key: str | None) -> dict[str, Any]:
    bullets = doc.bullets or ["本期无要点"]
    content_rows: list[list[dict[str, Any]]] = []
    if image_key:
        content_rows.append([{"tag": "img", "image_key": image_key}])
    for b in bullets:
        content_rows.append([{"tag": "text", "text": b}])
    content_rows.append([{"tag": "text", "text": doc.disclaimer}])
    return {
        "zh_cn": {
            "title": doc.title,
            "content": content_rows,
        }
    }


def resolve_post_image_key(
    client: httpx.Client,
    tenant_access_token: str,
    image_url: str | None,
) -> tuple[str | None, list[BriefingIssue]]:
    issues: list[BriefingIssue] = []
    if not image_url:
        return None, issues
    if not is_https_url(image_url):
        issues.append(
            BriefingIssue(
                code=ErrorCode.FEISHU_IMAGE_SKIPPED.value,
                summary="配图 URL 非 HTTPS，已跳过图片",
            ),
        )
        return None, issues
    raw, err = fetch_https_image(client, image_url)
    if err or raw is None:
        issues.append(
            BriefingIssue(
                code=ErrorCode.FEISHU_IMAGE_SKIPPED.value,
                summary=err or "配图下载失败",
            )
        )
        return None, issues
    key, up_err = upload_image_for_message(
        client,
        tenant_access_token,
        raw,
        guess_image_filename(image_url),
    )
    if not key:
        issues.append(
            BriefingIssue(
                code=ErrorCode.FEISHU_IMAGE_SKIPPED.value,
                summary=up_err or "飞书上传配图失败",
            )
        )
        return None, issues
    return key, issues
