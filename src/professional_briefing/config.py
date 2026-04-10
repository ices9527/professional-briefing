from __future__ import annotations

import os
from dataclasses import dataclass


def _getenv(name: str) -> str | None:
    v = os.getenv(name)
    if v is None:
        return None
    v = v.strip()
    return v or None


def parse_chat_ids(raw: str) -> list[str]:
    parts = [p.strip() for p in raw.split(",")]
    out: list[str] = []
    seen: set[str] = set()
    for p in parts:
        if not p:
            continue
        if p in seen:
            continue
        out.append(p)
        seen.add(p)
    return out


@dataclass(frozen=True, slots=True)
class FeishuConfig:
    app_id: str
    app_secret: str
    chat_ids: list[str]
    rate_limit_ms: int


def load_feishu_config() -> FeishuConfig:
    app_id = _getenv("BRIEFING_FEISHU_APP_ID")
    app_secret = _getenv("BRIEFING_FEISHU_APP_SECRET")
    chat_ids_raw = _getenv("BRIEFING_FEISHU_CHAT_IDS")
    rate_ms_raw = _getenv("BRIEFING_FEISHU_RATE_LIMIT_MS")

    if not app_id or not app_secret or not chat_ids_raw:
        missing = [
            k
            for k, v in [
                ("BRIEFING_FEISHU_APP_ID", app_id),
                ("BRIEFING_FEISHU_APP_SECRET", app_secret),
                ("BRIEFING_FEISHU_CHAT_IDS", chat_ids_raw),
            ]
            if not v
        ]
        raise RuntimeError(f"Missing required env var(s): {', '.join(missing)}")

    chat_ids = parse_chat_ids(chat_ids_raw)
    if not chat_ids:
        raise RuntimeError("BRIEFING_FEISHU_CHAT_IDS is empty after parsing")

    rate_ms = 300
    if rate_ms_raw is not None:
        rate_ms = int(rate_ms_raw)
        if rate_ms < 0:
            raise RuntimeError("BRIEFING_FEISHU_RATE_LIMIT_MS must be >= 0")

    return FeishuConfig(
        app_id=app_id,
        app_secret=app_secret,
        chat_ids=chat_ids,
        rate_limit_ms=rate_ms,
    )
