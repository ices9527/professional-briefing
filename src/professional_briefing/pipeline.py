from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from professional_briefing.config import FeishuConfig
from professional_briefing.document import BriefingDocument, BriefingIssue
from professional_briefing.errors import ERROR_SPECS, ErrorCode
from professional_briefing.feishu_api import (
    FeishuSendResult,
    get_tenant_token,
    send_chat_message,
    send_text_to_chat,
)
from professional_briefing.feishu_rich import build_post_content, resolve_post_image_key
from professional_briefing.runtime import get_run_id, sleep_ms


@dataclass(frozen=True, slots=True)
class FanoutSummary:
    ok: bool
    sent: int
    failed: int
    issues: list[BriefingIssue]


def format_short_failure(code: ErrorCode, summary: str, date: str) -> str:
    run_id = get_run_id()
    return f"[{code.value}] {summary}（date={date} run={run_id}）"


def resolve_effective_image_url(
    cli_override: str | None,
    sidecar_url: str | None,
) -> str | None:
    if cli_override is not None:
        url = cli_override.strip()
        return url or None
    if sidecar_url:
        u = sidecar_url.strip()
        if u:
            return u
    return None


def _append_chat_send_failure(
    issues: list[BriefingIssue],
    chat_id: str,
    send_result: FeishuSendResult,
) -> None:
    code = send_result.error_code or ErrorCode.FEISHU_SEND_FAILED
    summary = send_result.error_summary or ERROR_SPECS[code].message_template.format(
        detail="unknown"
    )
    issues.append(BriefingIssue(code=code.value, summary=f"{chat_id}: {summary}"))


def _deliver_post_or_text_fallback(
    client: httpx.Client,
    tenant_access_token: str,
    chat_id: str,
    post_body: dict[str, Any],
    text: str,
) -> tuple[bool, bool, FeishuSendResult | None]:
    r_post = send_chat_message(
        client,
        tenant_access_token,
        chat_id,
        "post",
        post_body,
    )
    if r_post.ok:
        return True, False, None
    r_text = send_text_to_chat(
        client,
        tenant_access_token,
        chat_id,
        text,
    )
    if r_text.ok:
        return True, True, None
    return False, False, r_text


def _fanout_rich_to_chats(
    client: httpx.Client,
    tenant_access_token: str,
    cfg: FeishuConfig,
    post_body: dict[str, Any],
    text: str,
    issues: list[BriefingIssue],
) -> tuple[int, int, bool]:
    sent = 0
    failed = 0
    used_text_fallback = False
    for idx, chat_id in enumerate(cfg.chat_ids):
        ok, fb, fail_r = _deliver_post_or_text_fallback(
            client, tenant_access_token, chat_id, post_body, text
        )
        if ok:
            sent += 1
            used_text_fallback = used_text_fallback or fb
        else:
            failed += 1
            if fail_r is not None:
                _append_chat_send_failure(issues, chat_id, fail_r)
        if idx != len(cfg.chat_ids) - 1:
            sleep_ms(cfg.rate_limit_ms)
    return sent, failed, used_text_fallback


def _execute_rich_fanout_body(
    client: httpx.Client,
    cfg: FeishuConfig,
    doc: BriefingDocument,
    text: str,
    image_url: str | None,
    issues: list[BriefingIssue],
) -> tuple[int, int, bool]:
    token = get_tenant_token(client, cfg.app_id, cfg.app_secret)
    image_key, img_issues = resolve_post_image_key(
        client,
        token.tenant_access_token,
        image_url,
    )
    issues.extend(img_issues)
    post_body = build_post_content(doc, image_key)
    return _fanout_rich_to_chats(
        client,
        token.tenant_access_token,
        cfg,
        post_body,
        text,
        issues,
    )


def _append_rich_fallback_issue(issues: list[BriefingIssue], doc: BriefingDocument) -> None:
    issues.append(
        BriefingIssue(
            code=ErrorCode.FEISHU_RICH_FALLBACK.value,
            summary=(
                f"富文本 post 发送失败，已降级为纯文本（date={doc.meta.date} run={get_run_id()}）"
            ),
        )
    )


def _append_fanout_aggregate_issues(
    issues: list[BriefingIssue],
    doc: BriefingDocument,
    failed: int,
    sent: int,
    used_text_fallback: bool,
) -> None:
    if used_text_fallback:
        _append_rich_fallback_issue(issues, doc)
    if failed > 0 and sent > 0:
        issues.append(
            BriefingIssue(
                code=ErrorCode.FEISHU_PARTIAL_FAILURE.value,
                summary=format_short_failure(
                    ErrorCode.FEISHU_PARTIAL_FAILURE,
                    "部分群发送失败",
                    doc.meta.date,
                ),
            )
        )
    if failed > 0 and sent == 0:
        issues.append(
            BriefingIssue(
                code=ErrorCode.FEISHU_SEND_FAILED.value,
                summary=format_short_failure(
                    ErrorCode.FEISHU_SEND_FAILED,
                    "全部群发送失败",
                    doc.meta.date,
                ),
            )
        )


def send_feishu_rich_fanout(
    cfg: FeishuConfig,
    doc: BriefingDocument,
    text: str,
    *,
    image_url_override: str | None = None,
    sidecar_image_url: str | None = None,
    http_client: httpx.Client | None = None,
) -> FanoutSummary:
    issues: list[BriefingIssue] = list(doc.issues)
    image_url = resolve_effective_image_url(
        image_url_override,
        sidecar_image_url,
    )

    def runner(client: httpx.Client) -> tuple[int, int, bool]:
        return _execute_rich_fanout_body(client, cfg, doc, text, image_url, issues)

    if http_client is not None:
        sent, failed, used_fb = runner(http_client)
    else:
        with httpx.Client() as client:
            sent, failed, used_fb = runner(client)

    _append_fanout_aggregate_issues(issues, doc, failed, sent, used_fb)
    ok = failed == 0
    return FanoutSummary(ok=ok, sent=sent, failed=failed, issues=issues)


def _fanout_text_to_chats(
    client: httpx.Client,
    tenant_access_token: str,
    cfg: FeishuConfig,
    text: str,
    issues: list[BriefingIssue],
) -> tuple[int, int]:
    sent = 0
    failed = 0
    for idx, chat_id in enumerate(cfg.chat_ids):
        r = send_text_to_chat(
            client=client,
            tenant_access_token=tenant_access_token,
            chat_id=chat_id,
            text=text,
        )
        if r.ok:
            sent += 1
        else:
            failed += 1
            code = r.error_code or ErrorCode.FEISHU_SEND_FAILED
            summary = r.error_summary or ERROR_SPECS[code].message_template.format(detail="unknown")
            issues.append(BriefingIssue(code=code.value, summary=f"{chat_id}: {summary}"))

        if idx != len(cfg.chat_ids) - 1:
            sleep_ms(cfg.rate_limit_ms)
    return sent, failed


def _append_text_fanout_aggregate_issues(
    issues: list[BriefingIssue],
    doc: BriefingDocument,
    failed: int,
    sent: int,
) -> None:
    if failed > 0 and sent > 0:
        issues.append(
            BriefingIssue(
                code=ErrorCode.FEISHU_PARTIAL_FAILURE.value,
                summary=format_short_failure(
                    ErrorCode.FEISHU_PARTIAL_FAILURE,
                    "部分群发送失败",
                    doc.meta.date,
                ),
            )
        )
    if failed > 0 and sent == 0:
        issues.append(
            BriefingIssue(
                code=ErrorCode.FEISHU_SEND_FAILED.value,
                summary=format_short_failure(
                    ErrorCode.FEISHU_SEND_FAILED,
                    "全部群发送失败",
                    doc.meta.date,
                ),
            )
        )


def send_feishu_text_fanout(
    cfg: FeishuConfig,
    doc: BriefingDocument,
    text: str,
    *,
    http_client: httpx.Client | None = None,
) -> FanoutSummary:
    issues: list[BriefingIssue] = list(doc.issues)
    sent = 0
    failed = 0

    def runner(client: httpx.Client) -> tuple[int, int]:
        token = get_tenant_token(client, cfg.app_id, cfg.app_secret)
        return _fanout_text_to_chats(client, token.tenant_access_token, cfg, text, issues)

    if http_client is not None:
        sent, failed = runner(http_client)
    else:
        with httpx.Client() as client:
            sent, failed = runner(client)

    _append_text_fanout_aggregate_issues(issues, doc, failed, sent)
    ok = failed == 0
    return FanoutSummary(ok=ok, sent=sent, failed=failed, issues=issues)
