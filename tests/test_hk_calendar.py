from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from professional_briefing.hk_calendar import should_run_daily_briefing


def test_saturday_not_run_when_strict_default() -> None:
    sat = datetime(2026, 1, 3, 7, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
    assert should_run_daily_briefing(at=sat) is False


def test_sunday_not_run_when_strict_default() -> None:
    sun = datetime(2026, 1, 4, 7, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
    assert should_run_daily_briefing(at=sun) is False


def test_hong_kong_holiday_not_run_when_strict_default() -> None:
    new_year = datetime(2026, 1, 1, 7, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
    assert should_run_daily_briefing(at=new_year) is False


def test_plain_weekday_runs_when_strict_default() -> None:
    fri = datetime(2026, 1, 2, 7, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
    assert should_run_daily_briefing(at=fri) is True


def test_relaxed_allows_hk_holiday(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BRIEFING_DAILY_GATE_STRICT", "false")
    new_year = datetime(2026, 1, 1, 7, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
    assert should_run_daily_briefing(at=new_year) is True


def test_relaxed_allows_saturday(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BRIEFING_DAILY_GATE_STRICT", "false")
    sat = datetime(2026, 1, 3, 7, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
    assert should_run_daily_briefing(at=sat) is True


def test_empty_strict_defaults_enforce_calendar(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BRIEFING_DAILY_GATE_STRICT", "")
    new_year = datetime(2026, 1, 1, 7, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
    assert should_run_daily_briefing(at=new_year) is False
