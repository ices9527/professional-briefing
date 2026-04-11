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


def build_briefing_document_dict(
    client: httpx.Client, cfg: ComposeConfig
) -> tuple[dict[str, Any], dict[str, Any]]:
    issues: list[dict[str, str]] = []
    date_iso = shanghai_today_iso()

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

    seen_urls: set[str] = set()
    domestic_kept: list[RssItem] = []
    for it in domestic_ordered:
        key = canonical_link(it.link)
        if key in seen_urls:
            continue
        seen_urls.add(key)
        domestic_kept.append(it)
    domestic_kept = domestic_kept[: cfg.domestic_max_bullets]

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

    intl_bullets: list[str] = []
    for row in av_rows[: cfg.international_limit]:
        title_en = row.get("title")
        link = row.get("url")
        if not isinstance(title_en, str) or not title_en.strip():
            continue
        if not isinstance(link, str) or not link.strip().lower().startswith(
            ("http://", "https://")
        ):
            continue
        zh = translate_headline_zh(
            client,
            base_url=cfg.llm_base_url,
            api_key=cfg.llm_api_key,
            model=cfg.llm_model,
            english_headline=title_en,
            timeout_s=cfg.llm_timeout_s,
        )
        if zh is None:
            clip = title_en.strip()
            if len(clip) > 120:
                clip = clip[:117] + "..."
            issues.append(
                {
                    "code": ErrorCode.LLM_TRANSLATE_SKIPPED.value,
                    "summary": f"国际要点翻译失败已跳过：{clip}",
                }
            )
            continue
        intl_bullets.append(f"【国际】{zh} {link.strip()}")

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
