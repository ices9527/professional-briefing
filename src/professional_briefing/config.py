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


def _require_compose_llm_av_keys() -> tuple[str, str, str, str]:
    keys = (
        "BRIEFING_ALPHAVANTAGE_API_KEY",
        "BRIEFING_LLM_BASE_URL",
        "BRIEFING_LLM_API_KEY",
        "BRIEFING_LLM_MODEL",
    )
    vals: list[str] = []
    missing: list[str] = []
    for k in keys:
        v = _getenv(k)
        if not v:
            missing.append(k)
        else:
            vals.append(v)
    if missing:
        raise RuntimeError(f"compose 缺少环境变量：{', '.join(missing)}")
    return vals[0], vals[1], vals[2], vals[3]


def _compose_bullet_limits() -> tuple[int, int]:
    intl_raw = _getenv("BRIEFING_INTERNATIONAL_NEWS_LIMIT") or "10"
    dom_raw = _getenv("BRIEFING_DOMESTIC_MAX_BULLETS") or "10"
    return max(1, int(intl_raw)), max(1, int(dom_raw))


def _compose_domestic_feeds_tuple() -> tuple[tuple[str, str], ...]:
    from professional_briefing.constants import (
        RSS_CCTV_02_01,
        RSS_CCTV_02_04,
        RSS_XINHUA_FORTUNE,
        RSS_XINHUA_POLITICS,
    )

    feeds: list[tuple[str, str]] = [
        (RSS_XINHUA_FORTUNE, "新华网"),
        (RSS_XINHUA_POLITICS, "新华网"),
    ]
    if _truthy_env("BRIEFING_CCTV_RSS_ENABLED"):
        feeds.append((RSS_CCTV_02_01, "央视网"))
        feeds.append((RSS_CCTV_02_04, "央视网"))
    return tuple(feeds)


def load_compose_config() -> ComposeConfig:
    from professional_briefing.constants import DEFAULT_AV_TOPICS

    av_key, llm_url, llm_key, llm_model = _require_compose_llm_av_keys()
    international_limit, domestic_max = _compose_bullet_limits()
    feeds = _compose_domestic_feeds_tuple()
    topics = _getenv("BRIEFING_AV_TOPICS") or DEFAULT_AV_TOPICS
    http_timeout_s = float(_getenv("BRIEFING_HTTP_TIMEOUT_S") or "30")
    llm_timeout_s = float(_getenv("BRIEFING_LLM_TIMEOUT_S") or "60")

    return ComposeConfig(
        alphavantage_api_key=av_key,
        llm_base_url=llm_url,
        llm_api_key=llm_key,
        llm_model=llm_model,
        international_limit=international_limit,
        domestic_max_bullets=domestic_max,
        domestic_feeds=feeds,
        av_topics=topics,
        http_timeout_s=http_timeout_s,
        llm_timeout_s=llm_timeout_s,
    )
