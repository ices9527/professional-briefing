"""US-E11-10：按 YAML 链路透拉取单行行情（Finnhub / yfinance / AKShare / 新浪）。"""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx

_ATTRIBUTION = {
    "finnhub": "Finnhub（延迟依套餐与标的而定，非交易所实时）",
    "yfinance": "Yahoo Finance / yfinance（非官方接口，延迟与完整性不保证）",
    "akshare": "AKShare 聚合公开源（字段与延迟以数据源为准）",
    "sina": "新浪 hq.sinajs（HTTP 拉取，延迟以接口为准）",
}

_ID_CURRENCY = {
    "sse_composite": "点",
    "csi300": "点",
    "hsi": "点",
    "hstech": "点",
    "sp500": "点",
    "nasdaq_ixic": "点",
    "btc": "USD",
    "brent": "USD/桶",
    "dxy": "点",
    "usdcny": "CNY/USD",
}


@dataclass(frozen=True, slots=True)
class QuoteParts:
    price: str
    change_pct: str | None
    currency: str | None
    quote_time: str | None
    attribution_key: str


def attribution_text(key: str) -> str:
    return _ATTRIBUTION.get(key, key)


def currency_for_instrument(inst_id: str) -> str:
    return _ID_CURRENCY.get(inst_id, "")


def _fmt_pct(dp: float | None) -> str | None:
    if dp is None:
        return None
    return f"{dp:+.2f}%"


def _fmt_price(val: float, *, decimals: int) -> str:
    return f"{val:.{decimals}f}"


def _utc_from_unix(ts: int | None) -> str | None:
    if ts is None or ts <= 0:
        return None
    return datetime.fromtimestamp(int(ts), tz=UTC).strftime("%Y-%m-%d %H:%M UTC")


def _finnhub_gap_sleep() -> None:
    raw = os.environ.get("BRIEFING_FINNHUB_REQUEST_INTERVAL_MS", "350")
    try:
        ms = int(raw)
    except ValueError:
        ms = 350
    time.sleep(max(0.0, ms / 1000.0))


def parse_sina_inner_csv(inner: str) -> tuple[float, float | None] | None:
    """解析 sinajs 引号内 CSV：A 股指数类一般为 名称,开,昨收,现价,..."""
    parts = inner.split(",")
    if len(parts) < 4:
        return None
    try:
        cur = float(parts[3])
    except ValueError:
        return None
    try:
        prev = float(parts[2])
    except ValueError:
        prev = None
    pct: float | None = None
    if prev and prev != 0:
        pct = (cur - prev) / prev * 100.0
    return cur, pct


def extract_sina_hq_lines(body: str) -> list[str]:
    """取 hq_str_* 赋值右侧引号内内容。"""
    return re.findall(r'var\s+hq_str_[^=]+="([^"]*)"', body)


def quote_finnhub(client: httpx.Client, symbol: str, token: str) -> QuoteParts | None:
    try:
        r = client.get(
            "https://finnhub.io/api/v1/quote",
            params={"symbol": symbol, "token": token},
            timeout=30.0,
        )
        r.raise_for_status()
        data = r.json()
        cur = data.get("c")
        if cur is None or (isinstance(cur, (int, float)) and float(cur) <= 0):
            return None
        dp = data.get("dp")
        dp_f = float(dp) if dp is not None else None
        t_raw = data.get("t")
        t_i = int(t_raw) if t_raw is not None else None
        sym_u = symbol.upper()
        decimals = 4 if sym_u.startswith("BINANCE:") else 2
        return QuoteParts(
            price=_fmt_price(float(cur), decimals=decimals),
            change_pct=_fmt_pct(dp_f),
            currency=None,
            quote_time=_utc_from_unix(t_i),
            attribution_key="finnhub",
        )
    finally:
        _finnhub_gap_sleep()


def _yfinance_last_close(symbol: str) -> tuple[float, float | None, Any] | None:
    import yfinance as yf  # noqa: PLC0415 — 重型依赖，按需导入

    hist = yf.Ticker(symbol).history(period="5d")
    if hist is None or hist.empty:
        return None
    last = hist.iloc[-1]
    close = float(last["Close"])
    prev_close: float | None = None
    if len(hist) > 1:
        prev_close = float(hist.iloc[-2]["Close"])
    return close, prev_close, last.name


def quote_yfinance(symbol: str, inst_id: str) -> QuoteParts | None:
    triple = _yfinance_last_close(symbol)
    if triple is None:
        return None
    close, prev_close, idx = triple
    pct: float | None = None
    if prev_close and prev_close != 0:
        pct = (close - prev_close) / prev_close * 100.0
    decimals = 4 if inst_id == "usdcny" else 2
    qt = None
    if hasattr(idx, "strftime"):
        qt = idx.strftime("%Y-%m-%d %H:%M UTC") if idx.tzinfo else str(idx)
    return QuoteParts(
        price=_fmt_price(close, decimals=decimals),
        change_pct=_fmt_pct(pct),
        currency=currency_for_instrument(inst_id) or None,
        quote_time=qt,
        attribution_key="yfinance",
    )


def _ak_df_cell(row: Any, names: tuple[str, ...]) -> Any:
    for n in names:
        if n in row.index:
            return row[n]
    return None


def _akshare_parse_pct(pct_v: Any) -> float | None:
    if pct_v is None:
        return None
    try:
        s = str(pct_v).replace("%", "")
        return float(s)
    except ValueError:
        return None


def _akshare_parts_from_row(r: Any, inst_id: str, pct_names: tuple[str, ...]) -> QuoteParts | None:
    price_v = _ak_df_cell(r, ("最新价", "最新", "price", "Price"))
    pct_v = _ak_df_cell(r, pct_names)
    if price_v is None:
        return None
    try:
        price_f = float(price_v)
    except (TypeError, ValueError):
        return None
    pct_f = _akshare_parse_pct(pct_v)
    return QuoteParts(
        price=_fmt_price(price_f, decimals=2),
        change_pct=_fmt_pct(pct_f),
        currency=currency_for_instrument(inst_id) or None,
        quote_time=None,
        attribution_key="akshare",
    )


def quote_akshare_a_index(code: str, inst_id: str) -> QuoteParts | None:
    import akshare as ak  # noqa: PLC0415

    df = ak.stock_zh_index_spot_em()
    if "代码" not in df.columns:
        return None
    hit = df[df["代码"].astype(str) == str(code)]
    if hit.empty:
        return None
    return _akshare_parts_from_row(hit.iloc[0], inst_id, ("涨跌幅", "涨跌幅%", "pct", "涨跌"))


def quote_akshare_hk(ticker: str, inst_id: str) -> QuoteParts | None:
    import akshare as ak  # noqa: PLC0415

    df = ak.stock_hk_index_spot_em()
    if "代码" not in df.columns:
        return None
    hit = df[df["代码"].astype(str).str.upper() == ticker.upper()]
    if hit.empty:
        return None
    return _akshare_parts_from_row(hit.iloc[0], inst_id, ("涨跌幅", "涨跌幅%", "pct"))


def quote_sina(client: httpx.Client, list_symbol: str, inst_id: str) -> QuoteParts | None:
    from urllib.parse import quote  # noqa: PLC0415

    q = quote(list_symbol, safe="")
    url = f"https://hq.sinajs.cn/list={q}"
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; professional-briefing/1.0)",
        "Referer": "https://finance.sina.com.cn/",
    }
    r = client.get(url, headers=headers, timeout=30.0)
    r.raise_for_status()
    body = r.content.decode("gbk", errors="replace")
    inners = extract_sina_hq_lines(body)
    if not inners:
        return None
    parsed = parse_sina_inner_csv(inners[0])
    if parsed is None:
        return None
    cur, pct = parsed
    return QuoteParts(
        price=_fmt_price(cur, decimals=4 if inst_id == "usdcny" else 2),
        change_pct=_fmt_pct(pct),
        currency=currency_for_instrument(inst_id) or None,
        quote_time=None,
        attribution_key="sina",
    )


def quote_akshare_for_instrument(inst_id: str, code: str | None) -> QuoteParts | None:
    if not code:
        return None
    if inst_id in {"hsi", "hstech"}:
        return quote_akshare_hk(code, inst_id)
    return quote_akshare_a_index(code, inst_id)
