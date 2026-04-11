from __future__ import annotations

import os
from typing import Any

import httpx


def _llm_debug_enabled() -> bool:
    v = (os.getenv("BRIEFING_LLM_DEBUG") or "").strip().lower()
    return v in {"1", "true", "yes", "on"}


def _debug_print(msg: str) -> None:
    if _llm_debug_enabled():
        print(f"[LLM debug] {msg}", flush=True)


def _chat_completions_url(base_url: str) -> str:
    root = base_url.rstrip("/")
    return f"{root}/chat/completions"


def _build_translate_body(model: str, english_headline: str) -> dict[str, Any]:
    prompt = (
        "将下列英文新闻标题译为简体中文标题。"
        "只输出一行标题正文，不要引号、不要解释、不要前缀。"
        f"\n\n{english_headline.strip()}"
    )
    return {
        "model": model,
        "temperature": 0.2,
        "messages": [{"role": "user", "content": prompt}],
    }


def _first_choice_content_line(payload: dict[str, Any]) -> str | None:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        err = payload.get("error")
        _debug_print(f"无 choices，payload keys={list(payload.keys())} error={err!r}")
        return None
    first = choices[0]
    if not isinstance(first, dict):
        return None
    msg = first.get("message")
    if not isinstance(msg, dict):
        return None
    content = msg.get("content")
    if not isinstance(content, str):
        return None
    line = content.strip().splitlines()[0].strip() if content.strip() else ""
    return line if line else None


def _post_chat_completion(
    client: httpx.Client,
    url: str,
    api_key: str,
    body: dict[str, Any],
    timeout_s: float,
) -> dict[str, Any] | None:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    try:
        resp = client.post(url, headers=headers, json=body, timeout=timeout_s)
    except Exception as e:
        _debug_print(f"POST {url} 异常: {e!s}")
        return None

    if resp.status_code >= 400:
        snippet = resp.text[:500].replace("\n", " ")
        _debug_print(f"HTTP {resp.status_code} {snippet}")
        return None

    try:
        return resp.json()
    except Exception as e:
        _debug_print(f"响应非 JSON: {e!s} body[:200]={resp.text[:200]!r}")
        return None


def translate_headline_zh(
    client: httpx.Client,
    *,
    base_url: str,
    api_key: str,
    model: str,
    english_headline: str,
    timeout_s: float,
) -> str | None:
    url = _chat_completions_url(base_url)
    body = _build_translate_body(model, english_headline)
    payload = _post_chat_completion(client, url, api_key, body, timeout_s)
    if payload is None:
        return None
    return _first_choice_content_line(payload)
