from __future__ import annotations

import json
import os
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo


def shanghai_now() -> datetime:
    return datetime.now(tz=ZoneInfo("Asia/Shanghai"))


def _daily_gate_should_enforce_calendar() -> bool:
    """是否应用「周六日 + 香港公众假期」跳过逻辑。

    环境变量 **`BRIEFING_DAILY_GATE_STRICT`**（仅此一项）：
    - **默认 True**（未设置或空）：周末与香港假均不发送。
    - **`false`/`0`/`no`/`off`/`n`**：**不拦截**，任意日历日均为 RUN（仅调试用）。
    """
    v = os.getenv("BRIEFING_DAILY_GATE_STRICT")
    if v is None or not str(v).strip():
        return True
    s = str(v).strip().lower()
    if s in {"0", "false", "no", "off", "n"}:
        return False
    return True


@lru_cache(maxsize=8)
def _hk_holiday_set_for_years(years: tuple[int, ...]) -> frozenset[date]:
    path = Path(__file__).with_name("hk_public_holidays.json")
    payload = json.loads(path.read_text(encoding="utf-8"))
    years_map: dict[str, list[str]] = payload.get("years") or {}
    out: set[date] = set()
    for y in years:
        for s in years_map.get(str(y), []):
            out.add(date.fromisoformat(s))
    return frozenset(out)


def should_run_daily_briefing(*, at: datetime | None = None) -> bool:
    """在 **Asia/Shanghai** 下：默认仅 **周一至周五且非香港公众假期** 返回 True。

    若关闭日历限制（见 `_daily_gate_should_enforce_calendar()`），则 **恒 True**。
    假期数据见 `hk_public_holidays.json`。
    """
    if at is None:
        at = shanghai_now()
    if not _daily_gate_should_enforce_calendar():
        return True
    d: date = at.date()
    if d.weekday() >= 5:
        return False
    years = (d.year - 1, d.year, d.year + 1)
    if d in _hk_holiday_set_for_years(years):
        return False
    return True
