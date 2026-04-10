from __future__ import annotations

from dataclasses import dataclass

import httpx

from professional_briefing.config import FeishuConfig
from professional_briefing.document import BriefingDocument, BriefingIssue
from professional_briefing.errors import ERROR_SPECS, ErrorCode
from professional_briefing.feishu_api import get_tenant_token, send_text_to_chat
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


def send_feishu_text_fanout(
    cfg: FeishuConfig,
    doc: BriefingDocument,
    text: str,
) -> FanoutSummary:
    issues: list[BriefingIssue] = []
    sent = 0
    failed = 0

    with httpx.Client() as client:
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
