from __future__ import annotations

import os
from dataclasses import dataclass


def _getenv(name: str) -> str | None:
    v = os.getenv(name)
    if v is None:
        return None
    v = v.strip()
    return v or None


def _truthy_env(name: str) -> bool:
    v = _getenv(name)
    if v is None:
        return False
    return v.lower() in {"1", "true", "yes", "on", "y"}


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
    fallback_image_url: str | None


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

    fallback = _getenv("BRIEFING_FALLBACK_IMAGE_URL")

    return FeishuConfig(
        app_id=app_id,
        app_secret=app_secret,
        chat_ids=chat_ids,
        rate_limit_ms=rate_ms,
        fallback_image_url=fallback,
    )


@dataclass(frozen=True, slots=True)
class ComposeConfig:
    alphavantage_api_key: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    international_limit: int
    domestic_max_bullets: int
    domestic_feeds: tuple[tuple[str, str], ...]
    av_topics: str
    http_timeout_s: float
    llm_timeout_s: float


def load_compose_config() -> ComposeConfig:
    from professional_briefing.constants import (
        DEFAULT_AV_TOPICS,
        RSS_CCTV_02_01,
        RSS_CCTV_02_04,
        RSS_XINHUA_FORTUNE,
        RSS_XINHUA_POLITICS,
    )

    av_key = _getenv("BRIEFING_ALPHAVANTAGE_API_KEY")
    llm_url = _getenv("BRIEFING_LLM_BASE_URL")
    llm_key = _getenv("BRIEFING_LLM_API_KEY")
    llm_model = _getenv("BRIEFING_LLM_MODEL")

    missing: list[str] = []
    if not av_key:
        missing.append("BRIEFING_ALPHAVANTAGE_API_KEY")
    if not llm_url:
        missing.append("BRIEFING_LLM_BASE_URL")
    if not llm_key:
        missing.append("BRIEFING_LLM_API_KEY")
    if not llm_model:
        missing.append("BRIEFING_LLM_MODEL")
    if missing:
        raise RuntimeError(f"compose 缺少环境变量：{', '.join(missing)}")

    intl_raw = _getenv("BRIEFING_INTERNATIONAL_NEWS_LIMIT") or "10"
    dom_raw = _getenv("BRIEFING_DOMESTIC_MAX_BULLETS") or "10"
    international_limit = max(1, int(intl_raw))
    domestic_max = max(1, int(dom_raw))

    feeds: list[tuple[str, str]] = [
        (RSS_XINHUA_FORTUNE, "新华网"),
        (RSS_XINHUA_POLITICS, "新华网"),
    ]
    if _truthy_env("BRIEFING_CCTV_RSS_ENABLED"):
        feeds.append((RSS_CCTV_02_01, "央视网"))
        feeds.append((RSS_CCTV_02_04, "央视网"))

    topics = _getenv("BRIEFING_AV_TOPICS") or DEFAULT_AV_TOPICS

    http_timeout_raw = _getenv("BRIEFING_HTTP_TIMEOUT_S") or "30"
    llm_timeout_raw = _getenv("BRIEFING_LLM_TIMEOUT_S") or "60"
    http_timeout_s = float(http_timeout_raw)
    llm_timeout_s = float(llm_timeout_raw)

    return ComposeConfig(
        alphavantage_api_key=av_key,
        llm_base_url=llm_url,
        llm_api_key=llm_key,
        llm_model=llm_model,
        international_limit=international_limit,
        domestic_max_bullets=domestic_max,
        domestic_feeds=tuple(feeds),
        av_topics=topics,
        http_timeout_s=http_timeout_s,
        llm_timeout_s=llm_timeout_s,
    )
