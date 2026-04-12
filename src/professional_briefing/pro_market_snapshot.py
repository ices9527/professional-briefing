"""US-E11-10：读 YAML → 链路透拉取 → Merge 写入 B 的 pro_market_snapshot。"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import yaml

from professional_briefing.pro_market_snapshot_sources import (
    QuoteParts,
    attribution_text,
    currency_for_instrument,
    quote_akshare_for_instrument,
    quote_finnhub,
    quote_sina,
    quote_yfinance,
)
from professional_briefing.validate import load_schema, validate_data


def _load_payload_loose(path: Path) -> dict[str, Any]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _pick_symbol(symbols: dict[str, Any], source: str) -> str | None:
    v = symbols.get(source)
    if v is None:
        return None
    s = str(v).strip()
    if not s or s.lower() == "null":
        return None
    return s


def _chain_for_region(defaults: dict[str, Any], region: str) -> list[str]:
    key = "source_chain_greater_china" if region == "greater_china" else "source_chain_global"
    raw = defaults.get(key)
    if not isinstance(raw, list):
        return []
    return [str(x) for x in raw]


_SourceHandler = Callable[
    [httpx.Client, str, dict[str, Any], str | None],
    QuoteParts | None,
]


def _h_finnhub(
    client: httpx.Client, symbol: str, _inst: dict[str, Any], finnhub_key: str | None
) -> QuoteParts | None:
    if not finnhub_key:
        return None
    return quote_finnhub(client, symbol, finnhub_key)


def _h_yfinance(
    _client: httpx.Client, symbol: str, inst: dict[str, Any], _finnhub_key: str | None
) -> QuoteParts | None:
    return quote_yfinance(symbol, str(inst.get("id", "")))


def _h_akshare(
    _client: httpx.Client, symbol: str, inst: dict[str, Any], _finnhub_key: str | None
) -> QuoteParts | None:
    return quote_akshare_for_instrument(str(inst.get("id", "")), symbol)


def _h_sina(
    client: httpx.Client, symbol: str, inst: dict[str, Any], _finnhub_key: str | None
) -> QuoteParts | None:
    return quote_sina(client, symbol, str(inst.get("id", "")))


_SOURCE_HANDLERS: dict[str, _SourceHandler] = {
    "finnhub": _h_finnhub,
    "yfinance": _h_yfinance,
    "akshare": _h_akshare,
    "sina": _h_sina,
}


def _try_one_source(
    client: httpx.Client,
    source: str,
    symbol: str | None,
    inst: dict[str, Any],
    finnhub_key: str | None,
) -> QuoteParts | None:
    if not symbol:
        return None
    handler = _SOURCE_HANDLERS.get(source)
    if handler is None:
        return None
    return handler(client, symbol, inst, finnhub_key)


def _snapshot_row(display_name: str, inst_id: str, parts: QuoteParts) -> dict[str, str]:
    row: dict[str, str] = {
        "name": display_name,
        "symbol": inst_id,
        "price": parts.price,
        "source_attribution": attribution_text(parts.attribution_key),
    }
    cur = parts.currency or currency_for_instrument(inst_id)
    if parts.change_pct:
        row["change_pct"] = parts.change_pct
    if cur:
        row["currency"] = cur
    if parts.quote_time:
        row["quote_time"] = parts.quote_time
    return row


def _scan_source_chain(
    client: httpx.Client,
    chain: list[str],
    symbols: dict[str, Any],
    inst: dict[str, Any],
    inst_id: str,
    finnhub_key: str | None,
) -> tuple[QuoteParts | None, str | None]:
    err: str | None = None
    for src in chain:
        sym = _pick_symbol(symbols, src)
        try:
            parts = _try_one_source(client, src, sym, inst, finnhub_key)
        except (httpx.HTTPError, OSError, ValueError, KeyError) as e:
            err = f"{inst_id}/{src}: {e}"
            parts = None
        if parts is not None:
            return parts, None
    return None, err


def _fetch_instrument_row(
    client: httpx.Client,
    inst: dict[str, Any],
    defaults: dict[str, Any],
    finnhub_key: str | None,
) -> tuple[dict[str, str] | None, str | None]:
    inst_id = inst.get("id")
    display_name = inst.get("display_name")
    region = str(inst.get("region", "global"))
    symbols = inst.get("symbols")
    if not isinstance(symbols, dict) or not inst_id or not display_name:
        return None, f"标的配置不完整：{inst!r}"
    chain = _chain_for_region(defaults, region)
    if not chain:
        return None, f"{inst_id}: 无可用 source 链"
    parts, err = _scan_source_chain(client, chain, symbols, inst, str(inst_id), finnhub_key)
    if parts is not None:
        return _snapshot_row(str(display_name), str(inst_id), parts), None
    return None, err or f"{inst_id}: 全链路透失败"


def load_tickers_config(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as e:
        return None, str(e)
    data = yaml.safe_load(raw)
    if not isinstance(data, dict):
        return None, "YAML 根须为 mapping"
    insts = data.get("instruments")
    if not isinstance(insts, list) or not insts:
        return None, "instruments 须为非空 list"
    return data, None


def _collect_rows(
    instruments: list[Any],
    defaults: dict[str, Any],
    finnhub_key: str | None,
    msgs: list[str],
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with httpx.Client() as client:
        for inst in instruments:
            if not isinstance(inst, dict):
                msgs.append(f"跳过非 dict 标的：{inst!r}")
                continue
            row, w = _fetch_instrument_row(client, inst, defaults, finnhub_key)
            if w:
                msgs.append(w)
            if row:
                rows.append(row)
    return rows


def _persist_payload(
    payload_path: Path,
    schema_path: Path,
    rows: list[dict[str, str]],
    msgs: list[str],
) -> int:
    base = _load_payload_loose(payload_path)
    out = {**base, "pro_market_snapshot": rows}
    schema = load_schema(schema_path)
    vr = validate_data(out, schema)
    if not vr.ok:
        detail = vr.errors[0] if vr.errors else "未知校验错误"
        msgs.append(f"合并后 B 未通过 schema：{detail}")
        return 2
    payload_path.parent.mkdir(parents=True, exist_ok=True)
    payload_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    msgs.append(f"已写入 {len(rows)} 条快照 → {payload_path}")
    return 0


def run_market_snapshot_update(
    *,
    tickers_yaml: Path,
    payload_path: Path,
    schema_path: Path,
    finnhub_key: str | None,
) -> tuple[int, list[str]]:
    """返回 (exit_code, stderr_messages)。exit 2 = 校验或 IO 失败；0 = 已尽力写入。"""
    msgs: list[str] = []
    cfg, err = load_tickers_config(tickers_yaml)
    if cfg is None:
        msgs.append(err or "YAML 无效")
        return 2, msgs

    defaults = cfg.get("defaults")
    if not isinstance(defaults, dict):
        defaults = {}

    instruments = cfg["instruments"]
    if not isinstance(instruments, list):
        msgs.append("instruments 须为 list")
        return 2, msgs

    rows = _collect_rows(instruments, defaults, finnhub_key, msgs)
    code = _persist_payload(payload_path, schema_path, rows, msgs)
    return code, msgs


def main_cli(
    *,
    tickers_yaml: Path,
    payload_path: Path,
    pro_schema_path: Path,
    finnhub_key: str | None,
) -> int:
    code, msgs = run_market_snapshot_update(
        tickers_yaml=tickers_yaml,
        payload_path=payload_path,
        schema_path=pro_schema_path,
        finnhub_key=finnhub_key,
    )
    for m in msgs:
        if m.startswith("已写入"):
            print(m)
        else:
            print(m, file=sys.stderr)
    return code
