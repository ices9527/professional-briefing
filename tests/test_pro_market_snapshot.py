from __future__ import annotations

import json
from pathlib import Path

import pytest

from professional_briefing.pro_market_snapshot import _snapshot_row, run_market_snapshot_update
from professional_briefing.pro_market_snapshot_sources import (
    QuoteParts as QP,
)
from professional_briefing.pro_market_snapshot_sources import (
    extract_sina_hq_lines,
    parse_sina_inner_csv,
)


def test_parse_sina_inner_csv_basic() -> None:
    inner = "上证指数,3262.08,3203.82,3265.00,3300.00,3250.00"
    r = parse_sina_inner_csv(inner)
    assert r is not None
    cur, pct = r
    assert cur == 3265.00
    assert pct is not None
    assert abs(pct - (3265.0 - 3203.82) / 3203.82 * 100) < 0.01


def test_extract_sina_hq_lines() -> None:
    body = 'var hq_str_sh000001="上证指数,1,2,3.5";\n'
    assert extract_sina_hq_lines(body) == ["上证指数,1,2,3.5"]


def test_snapshot_row_optional_fields() -> None:
    row = _snapshot_row("测试", "t1", QP("1.00", None, None, None, "yfinance"))
    assert row["name"] == "测试"
    assert row["symbol"] == "t1"
    assert row["price"] == "1.00"
    assert "change_pct" not in row
    assert "yfinance" in row["source_attribution"]


def test_run_market_snapshot_update_writes_valid_payload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from professional_briefing import pro_market_snapshot as pms

    yaml_path = tmp_path / "t.yaml"
    yaml_path.write_text(
        """
version: 1
defaults:
  source_chain_greater_china: [akshare]
  source_chain_global: [finnhub]
instruments:
  - id: sse_composite
    display_name: 上证指数
    region: greater_china
    symbols: { akshare: "000001" }
""",
        encoding="utf-8",
    )
    out_path = tmp_path / "b.json"
    out_path.write_text("{}", encoding="utf-8")
    schema = Path(__file__).resolve().parents[1] / "schemas" / "briefing-professional.v0.json"

    fake = QP("3000.00", "+0.10%", "点", "2026-01-01", "akshare")

    def _fake_fetch(
        _client: object,
        inst: dict,
        _defaults: dict,
        _key: str | None,
    ) -> tuple[dict[str, str] | None, str | None]:
        if inst.get("id") == "sse_composite":
            return _snapshot_row("上证指数", "sse_composite", fake), None
        return None, "missing"

    monkeypatch.setattr(pms, "_fetch_instrument_row", _fake_fetch)

    code, msgs = run_market_snapshot_update(
        tickers_yaml=yaml_path,
        payload_path=out_path,
        schema_path=schema,
        finnhub_key=None,
    )
    assert code == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert len(data["pro_market_snapshot"]) == 1
    assert data["pro_market_snapshot"][0]["price"] == "3000.00"
