from __future__ import annotations

from typing import Final

# US-E11-08 / §5.5：综述 LLM 失败时的固定降级句（页面正文，转义后展示）
PRO_OVERVIEW_LLM_FALLBACK_ZH: Final[str] = (
    "本日综述未能自动生成，请以下方「国际要闻」「大中华新闻」中的要点及原文链接为准；"
    "若需排查原因，请查看本期 issues 中的说明。"
)

GLANCE_KEYS_ORDER: Final[tuple[str, ...]] = ("美股", "中国股票", "美债", "外汇", "大宗")
