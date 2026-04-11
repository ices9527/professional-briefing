from __future__ import annotations

from typing import Any

import httpx

ALPHAVANTAGE_URL = "https://www.alphavantage.co/query"


def fetch_news_sentiment(
    client: httpx.Client,
    *,
    api_key: str,
    limit: int,
    topics: str,
    timeout_s: float,
) -> tuple[list[dict[str, Any]], str | None]:
    params = {
        "function": "NEWS_SENTIMENT",
        "apikey": api_key,
        "limit": str(max(1, min(limit, 1000))),
        "topics": topics,
    }
    try:
        resp = client.get(ALPHAVANTAGE_URL, params=params, timeout=timeout_s)
    except Exception as e:  # noqa: BLE001
        return [], f"Alpha Vantage 请求失败: {e}"

    if resp.status_code in (403, 429):
        return [], f"Alpha Vantage HTTP {resp.status_code}"

    if resp.status_code >= 400:
        return [], f"Alpha Vantage HTTP {resp.status_code}"

    try:
        data: dict[str, Any] = resp.json()
    except Exception as e:  # noqa: BLE001
        return [], f"Alpha Vantage 非 JSON 响应: {e}"

    err = data.get("Error Message") or data.get("Information") or data.get("Note")
    if err and "feed" not in data:
        return [], f"Alpha Vantage: {err}" if isinstance(err, str) else "Alpha Vantage: 响应异常"

    feed = data.get("feed")
    if not isinstance(feed, list):
        return [], "Alpha Vantage: 缺少 feed 列表"

    out: list[dict[str, Any]] = []
    for row in feed:
        if isinstance(row, dict):
            out.append(row)
    return out, None
