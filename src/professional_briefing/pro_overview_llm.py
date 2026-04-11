from __future__ import annotations

import os
from typing import Any

import httpx

from professional_briefing.constants_professional import PRO_OVERVIEW_LLM_FALLBACK_ZH


def _llm_debug_enabled() -> bool:
    v = (os.getenv("BRIEFING_LLM_DEBUG") or "").strip().lower()
    return v in {"1", "true", "yes", "on"}


def _debug_print(msg: str) -> None:
    if _llm_debug_enabled():
        print(f"[pro-overview LLM] {msg}", flush=True)


def _chat_completions_url(base_url: str) -> str:
    return f"{base_url.rstrip('/')}/chat/completions"


def _first_choice_content_full(payload: dict[str, Any]) -> str | None:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        err = payload.get("error")
        _debug_print(f"无 choices，error={err!r}")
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
    text = content.strip()
    return text if text else None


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
        _debug_print(f"POST 异常: {e!s}")
        return None
    if resp.status_code >= 400:
        snippet = resp.text[:500].replace("\n", " ")
        _debug_print(f"HTTP {resp.status_code} {snippet}")
        return None
    try:
        return resp.json()
    except Exception as e:
        _debug_print(f"响应非 JSON: {e!s}")
        return None


def _build_user_prompt(bullets: list[str], snapshot_rows: list[dict[str, Any]]) -> str:
    lines = [
        "以下为今日晨报的结构化要点。请只依据这些内容用中文写 1～2 段「隔夜市场综述」。",
        "禁止编造未在要点中出现的事实、机构名或数字。若某领域无要点，不要臆测。",
        "要点中出现的 http(s) 链接请在综述中保留为可点击的 URL 文本。",
        "",
        "---要点开始---",
    ]
    for b in bullets[:120]:
        lines.append(b)
    lines.append("---要点结束---")
    if snapshot_rows:
        lines.append("---市场快照（摘录，须与要点一致）---")
        for r in snapshot_rows[:30]:
            nm = r.get("name", "")
            px = r.get("price", "")
            ch = r.get("change_pct", "")
            src = r.get("source_attribution", "")
            lines.append(f"{nm} | {px} | {ch} | {src}")
    return "\n".join(lines)


def _split_paragraphs(text: str) -> list[str]:
    chunks = [p.strip() for p in text.split("\n\n") if p.strip()]
    if chunks:
        return chunks
    return [text.strip()] if text.strip() else []


def generate_overnight_overview_paragraphs(
    client: httpx.Client,
    *,
    base_url: str,
    api_key: str,
    model: str,
    timeout_s: float,
    bullets: list[str],
    snapshot_rows: list[dict[str, Any]],
    max_retries: int,
) -> tuple[list[str] | None, str | None]:
    """
    调用 LLM 生成综述段落。
    成功返回 (paragraphs, None)；失败返回 (None, 简短错误说明)。
    """
    url = _chat_completions_url(base_url)
    sys_msg = (
        "你是资深中文财经编辑，负责把输入要点整理为简报综述。"
        "严格遵守用户指示：不编造事实，不添加要点中不存在的内容。"
    )
    user_msg = _build_user_prompt(bullets, snapshot_rows)
    body: dict[str, Any] = {
        "model": model,
        "temperature": 0.3,
        "messages": [
            {"role": "system", "content": sys_msg},
            {"role": "user", "content": user_msg},
        ],
    }
    attempts = max(1, max_retries + 1)
    last_err = "无响应"
    for _ in range(attempts):
        payload = _post_chat_completion(client, url, api_key, body, timeout_s)
        if payload is None:
            last_err = "HTTP 或网络错误"
            continue
        content = _first_choice_content_full(payload)
        if content is None:
            last_err = "模型未返回正文"
            continue
        paras = _split_paragraphs(content)
        if paras:
            return paras, None
        last_err = "正文为空"
    return None, last_err


def fallback_overview_paragraphs() -> list[str]:
    return [PRO_OVERVIEW_LLM_FALLBACK_ZH]
