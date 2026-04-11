from __future__ import annotations

from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from professional_briefing.alphavantage import fetch_news_sentiment
from professional_briefing.config import ComposeConfig
from professional_briefing.constants import DEFAULT_DISCLAIMER
from professional_briefing.errors import ErrorCode
from professional_briefing.llm_openai_compat import translate_headline_zh
from professional_briefing.rss import RssItem, canonical_link, fetch_rss_items
from professional_briefing.sidecar import build_sidecar_v0


def shanghai_today_iso() -> str:
    return datetime.now(ZoneInfo("Asia/Shanghai")).date().isoformat()


def _featured_https_enclosure(domestic_kept: list[RssItem]) -> tuple[str | None, str | None]:
    for it in domestic_kept:
        u = it.enclosure_url
        if u and u.strip().lower().startswith("https://"):
            return u.strip(), "rss_enclosure"
    return None, None


def _gather_domestic_items(
    client: httpx.Client,
    cfg: ComposeConfig,
    issues: list[dict[str, str]],
) -> list[RssItem]:
    domestic_ordered: list[RssItem] = []
    for url, default_src in cfg.domestic_feeds:
        items, err = fetch_rss_items(
            client,
            url,
            default_source=default_src,
            timeout_s=cfg.http_timeout_s,
        )
        if err:
            issues.append({"code": ErrorCode.RSS_FEED.value, "summary": err})
        domestic_ordered.extend(items)
    return domestic_ordered


def _dedupe_limit_domestic(
    domestic_ordered: list[RssItem],
    domestic_max: int,
) -> list[RssItem]:
    seen_urls: set[str] = set()
    domestic_kept: list[RssItem] = []
    for it in domestic_ordered:
        key = canonical_link(it.link)
        if key in seen_urls:
            continue
        seen_urls.add(key)
        domestic_kept.append(it)
    return domestic_kept[:domestic_max]


def _intl_row_headline_url(row: dict[str, Any]) -> tuple[str, str] | None:
    title_en = row.get("title")
    link = row.get("url")
    if not isinstance(title_en, str) or not title_en.strip():
        return None
    if not isinstance(link, str) or not link.strip().lower().startswith(("http://", "https://")):
        return None
    return title_en.strip(), link.strip()


def _append_llm_skip_issue(issues: list[dict[str, str]], title_en: str) -> None:
    clip = title_en.strip()
    if len(clip) > 120:
        clip = clip[:117] + "..."
    issues.append(
        {
            "code": ErrorCode.LLM_TRANSLATE_SKIPPED.value,
            "summary": f"国际要点翻译失败已跳过：{clip}",
        }
    )


def _intl_row_to_bullet_or_issue(
    client: httpx.Client,
    cfg: ComposeConfig,
    row: dict[str, Any],
    issues: list[dict[str, str]],
) -> str | None:
    pair = _intl_row_headline_url(row)
    if pair is None:
        return None
    title_en, link = pair
    zh = translate_headline_zh(
        client,
        base_url=cfg.llm_base_url,
        api_key=cfg.llm_api_key,
        model=cfg.llm_model,
        english_headline=title_en,
        timeout_s=cfg.llm_timeout_s,
    )
    if zh is None:
        _append_llm_skip_issue(issues, title_en)
        return None
    return f"【国际】{zh} {link}"


def _international_bullets(
    client: httpx.Client,
    cfg: ComposeConfig,
    av_rows: list[dict[str, Any]],
    issues: list[dict[str, str]],
) -> list[str]:
    intl_bullets: list[str] = []
    for row in av_rows[: cfg.international_limit]:
        b = _intl_row_to_bullet_or_issue(client, cfg, row, issues)
        if b:
            intl_bullets.append(b)
    return intl_bullets


def build_briefing_document_dict(
    client: httpx.Client, cfg: ComposeConfig
) -> tuple[dict[str, Any], dict[str, Any]]:
    issues: list[dict[str, str]] = []
    date_iso = shanghai_today_iso()

    domestic_ordered = _gather_domestic_items(client, cfg, issues)
    domestic_kept = _dedupe_limit_domestic(domestic_ordered, cfg.domestic_max_bullets)
    dom_bullets = [f"【国内】{it.title}（{it.source}） {it.link}" for it in domestic_kept]

    av_rows, av_err = fetch_news_sentiment(
        client,
        api_key=cfg.alphavantage_api_key,
        limit=cfg.international_limit,
        topics=cfg.av_topics,
        timeout_s=cfg.http_timeout_s,
    )
    if av_err:
        issues.append({"code": ErrorCode.ALPHAVANTAGE.value, "summary": av_err})

    intl_bullets = _international_bullets(client, cfg, av_rows, issues)
    bullets = dom_bullets + intl_bullets

    feat_url, feat_src = _featured_https_enclosure(domestic_kept)
    sidecar = build_sidecar_v0(
        featured_image_url=feat_url,
        featured_image_source=feat_src,
    )

    doc_dict: dict[str, Any] = {
        "meta": {
            "date": date_iso,
            "timezone": "Asia/Shanghai",
            "version": "v0",
        },
        "title": f"专业晨报（{date_iso}）",
        "bullets": bullets,
        "disclaimer": DEFAULT_DISCLAIMER,
        "issues": issues,
    }
    return doc_dict, sidecar
