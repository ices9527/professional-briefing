from __future__ import annotations

from dataclasses import dataclass

import httpx

from professional_briefing.config import FeishuConfig
from professional_briefing.document import BriefingDocument, BriefingIssue
from professional_briefing.errors import ERROR_SPECS, ErrorCode
from professional_briefing.feishu_api import get_tenant_token, send_chat_message, send_text_to_chat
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
    cfg_fallback: str | None,
) -> str | None:
    if cli_override is not None:
        url = cli_override.strip()
        return url or None
    if sidecar_url:
        u = sidecar_url.strip()
        if u:
            return u
    fb = (cfg_fallback or "").strip()
    return fb or None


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
    sent = 0
    failed = 0
    used_text_fallback = False

    image_url = resolve_effective_image_url(
        image_url_override,
        sidecar_image_url,
        cfg.fallback_image_url,
    )

    def run(client: httpx.Client) -> None:
        nonlocal sent, failed, used_text_fallback
        token = get_tenant_token(client, cfg.app_id, cfg.app_secret)

        image_key, img_issues = resolve_post_image_key(
            client,
            token.tenant_access_token,
            image_url,
        )
        issues.extend(img_issues)

        post_body = build_post_content(doc, image_key)

        for idx, chat_id in enumerate(cfg.chat_ids):
            r_post = send_chat_message(
                client,
                token.tenant_access_token,
                chat_id,
                "post",
                post_body,
            )
            if r_post.ok:
                sent += 1
            else:
                r_text = send_text_to_chat(
                    client,
                    token.tenant_access_token,
                    chat_id,
                    text,
                )
                if r_text.ok:
                    sent += 1
                    used_text_fallback = True
                else:
                    failed += 1
                    code = r_text.error_code or ErrorCode.FEISHU_SEND_FAILED
                    summ = r_text.error_summary or ERROR_SPECS[code].message_template.format(
                        detail="unknown"
                    )
                    issues.append(BriefingIssue(code=code.value, summary=f"{chat_id}: {summ}"))

            if idx != len(cfg.chat_ids) - 1:
                sleep_ms(cfg.rate_limit_ms)

    if http_client is not None:
        run(http_client)
    else:
        with httpx.Client() as client:
            run(client)

    if used_text_fallback:
        issues.append(
            BriefingIssue(
                code=ErrorCode.FEISHU_RICH_FALLBACK.value,
                summary=(
                    f"富文本 post 发送失败，已降级为纯文本（date={doc.meta.date} "
                    f"run={get_run_id()}）"
                ),
            )
        )

    ok = failed == 0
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

    return FanoutSummary(ok=ok, sent=sent, failed=failed, issues=issues)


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

    def run(client: httpx.Client) -> None:
        nonlocal sent, failed
        token = get_tenant_token(client, cfg.app_id, cfg.app_secret)

        for idx, chat_id in enumerate(cfg.chat_ids):
            r = send_text_to_chat(
                client=client,
                tenant_access_token=token.tenant_access_token,
                chat_id=chat_id,
                text=text,
            )
            if r.ok:
                sent += 1
            else:
                failed += 1
                code = r.error_code or ErrorCode.FEISHU_SEND_FAILED
                summary = r.error_summary or ERROR_SPECS[code].message_template.format(
                    detail="unknown"
                )
                issues.append(BriefingIssue(code=code.value, summary=f"{chat_id}: {summary}"))

            if idx != len(cfg.chat_ids) - 1:
                sleep_ms(cfg.rate_limit_ms)

    if http_client is not None:
        run(http_client)
    else:
        with httpx.Client() as client:
            run(client)

    ok = failed == 0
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

    return FanoutSummary(ok=ok, sent=sent, failed=failed, issues=issues)
