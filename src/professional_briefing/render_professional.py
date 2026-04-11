from __future__ import annotations

import html
import re
from typing import Any

from professional_briefing.constants_professional import GLANCE_KEYS_ORDER
from professional_briefing.document import BriefingDocument, BriefingIssue
from professional_briefing.professional_merge import ProfessionalMergedView

_URL_RE = re.compile(r"(https?://[^\s<]+)")


def _linkify_escaped(s: str) -> str:
    esc = html.escape(s)
    parts = _URL_RE.split(esc)
    out: list[str] = []
    for p in parts:
        if p.startswith("http://") or p.startswith("https://"):
            safe = html.escape(p, quote=True)
            out.append(f'<a href="{safe}">{p}</a>')
        else:
            out.append(p)
    return "".join(out)


def _chg_class(change_pct: str | None) -> str:
    if not change_pct:
        return ""
    t = change_pct.strip()
    if t.startswith("+"):
        return "up"
    if t.startswith("-"):
        return "down"
    return ""


_PROFESSIONAL_CSS = """
    * { box-sizing: border-box; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
      margin: 0;
      padding: 16px;
      background: #fafafa;
      color: #333;
      line-height: 1.5;
    }
    .container {
      position: relative;
      max-width: 600px;
      margin: 0 auto;
      background: white;
      border-radius: 12px;
      overflow: hidden;
      box-shadow: 0 2px 16px rgba(0, 0, 0, 0.06);
    }
    .page-watermark-layer {
      position: absolute;
      inset: 0;
      z-index: 0;
      pointer-events: none;
      border-radius: inherit;
      opacity: 0.08;
      overflow: hidden;
    }
    .page-watermark-layer .wm-inner {
      position: absolute;
      top: 38%;
      left: 0;
      right: 0;
      text-align: center;
      font-size: clamp(22px, 5vw, 40px);
      font-weight: 800;
      color: #4f46e5;
      line-height: 1.2;
      padding: 0 12px;
      word-break: break-word;
    }
    .header, .content, .footer { position: relative; z-index: 1; }
    .header {
      background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%);
      color: white;
      padding: 32px 24px;
      text-align: center;
      position: relative;
      overflow: hidden;
    }
    .header-watermark {
      position: absolute;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%);
      font-size: clamp(40px, 8vw, 80px);
      font-weight: 900;
      letter-spacing: 0.05em;
      color: rgba(255, 255, 255, 0.15);
      pointer-events: none;
      z-index: 1;
      white-space: nowrap;
      user-select: none;
    }
    .header-title {
      font-size: 22px;
      font-weight: 700;
      margin: 0 0 8px 0;
      position: relative;
      z-index: 2;
    }
    .header-sub {
      margin: 0;
      font-size: 13px;
      opacity: 0.9;
      position: relative;
      z-index: 2;
    }
    .header-info {
      position: relative;
      z-index: 2;
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      font-size: 14px;
      opacity: 0.95;
      margin-top: 20px;
    }
    .info-item { text-align: center; }
    .info-label {
      display: block;
      font-size: 12px;
      opacity: 0.8;
      margin-bottom: 4px;
    }
    .info-value { font-weight: 600; font-size: 16px; }
    .content { padding: 24px; }
    .section-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin: 24px 0 14px;
      padding-bottom: 8px;
      border-bottom: 1px solid #f0f0f0;
    }
    .section-head:first-child { margin-top: 0; }
    .section-head .name {
      font-size: 17px;
      font-weight: 600;
      color: #1a1a1a;
    }
    .snapshot {
      border: 1px solid #e5e7eb;
      border-radius: 8px;
      padding: 12px 14px;
      font-size: 13px;
      background: rgba(255, 255, 255, 0.96);
    }
    .snapshot-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 8px 0;
      border-bottom: 1px solid #f1f5f9;
      gap: 12px;
    }
    .snapshot-row:last-child { border-bottom: none; }
    .snapshot-row .label { color: #374151; }
    .snapshot-row .nums {
      text-align: right;
      font-variant-numeric: tabular-nums;
      display: flex;
      gap: 10px;
      align-items: baseline;
    }
    .snapshot-row .px { color: #6b7280; font-weight: 500; }
    .up { color: #16a34a; font-weight: 600; }
    .down { color: #dc2626; font-weight: 600; }
    .snap-foot {
      font-size: 11px;
      color: #6b7280;
      margin: 10px 0 0;
      line-height: 1.4;
    }
    .lead {
      font-size: 15px;
      line-height: 1.6;
      color: #1a1a1a;
    }
    .lead p { margin: 0 0 12px; }
    .lead p:last-child { margin-bottom: 0; }
    .lead a { color: #2563eb; text-decoration: none; }
    .lead a:hover { text-decoration: underline; }
    .muted-box {
      font-size: 14px;
      color: #64748b;
      padding: 12px;
      background: #f8fafc;
      border-radius: 8px;
      border: 1px solid #e2e8f0;
    }
    ul.brief-bullets {
      margin: 0;
      padding-left: 1.2rem;
      font-size: 14px;
      color: #334155;
    }
    ul.brief-bullets li { margin-bottom: 10px; }
    ul.brief-bullets li:last-child { margin-bottom: 0; }
    .glance-grid { display: grid; gap: 12px; }
    @media (min-width: 480px) {
      .glance-grid { grid-template-columns: 1fr 1fr; }
    }
    .glance-item {
      padding: 12px;
      background: #fafafa;
      border-radius: 8px;
      border: 1px solid #f0f0f0;
    }
    .glance-item .gl-label {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: #6b7280;
      margin-bottom: 6px;
    }
    .glance-item p {
      margin: 0;
      font-size: 14px;
      color: #374151;
      line-height: 1.5;
    }
    .glance-wide { grid-column: 1 / -1; }
    .cal-list {
      list-style: none;
      margin: 0;
      padding: 0;
      font-size: 14px;
    }
    .cal-list li {
      display: grid;
      grid-template-columns: 5rem 1fr;
      gap: 12px;
      padding: 10px 0;
      border-bottom: 1px solid #f0f0f0;
    }
    .cal-list li:last-child { border-bottom: none; }
    .cal-list .t {
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      color: #6b7280;
      font-size: 13px;
    }
    .audio-pill {
      margin-top: 16px;
      position: relative;
      z-index: 2;
    }
    .audio-pill button {
      font-family: inherit;
      font-size: 13px;
      font-weight: 500;
      padding: 8px 16px;
      border-radius: 6px;
      border: 1px solid rgba(255, 255, 255, 0.35);
      background: rgba(255, 255, 255, 0.15);
      color: #fff;
      cursor: default;
      backdrop-filter: blur(8px);
    }
    .footer {
      margin-top: 0;
      padding: 20px 24px;
      background: #f8f9fa;
      border-top: 1px solid #e5e7eb;
      text-align: center;
    }
    .footer-content {
      font-size: 13px;
      color: #6b7280;
      line-height: 1.6;
    }
    .issues-box {
      margin-top: 16px;
      font-size: 12px;
      color: #92400e;
      text-align: left;
      max-width: 560px;
      margin-left: auto;
      margin-right: auto;
    }
    @media (max-width: 480px) {
      body { padding: 12px; }
      .header { padding: 24px 20px; }
      .content { padding: 20px; }
      .header-info { grid-template-columns: 1fr; gap: 12px; }
    }
"""


def _snapshot_block(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return '<div class="muted-box">本日暂无市场快照供数。</div>'
    parts: list[str] = ['<div class="snapshot">']
    for r in rows:
        nm = html.escape(str(r.get("name", "")))
        px = html.escape(str(r.get("price", "")))
        ch = r.get("change_pct")
        ch_s = html.escape(str(ch)) if ch is not None and str(ch) else ""
        cc = _chg_class(str(ch) if ch is not None else "")
        span_cls = f'<span class="{cc}">{ch_s}</span>' if ch_s else ""
        parts.append(
            f'<div class="snapshot-row"><span class="label">{nm}</span>'
            f'<span class="nums"><span class="px">{px}</span>{span_cls}</span></div>'
        )
    sources = list(
        dict.fromkeys(
            str(r.get("source_attribution", "")).strip()
            for r in rows
            if r.get("source_attribution")
        )
    )
    foot = "；".join(sources) if sources else "请标注行情来源、延时及使用协议。"
    parts.append(f'<p class="snap-foot">{html.escape(foot)}</p></div>')
    return "".join(parts)


def _lead_block(paragraphs: list[str]) -> str:
    if not paragraphs:
        return '<div class="muted-box">（无综述正文）</div>'
    ps = "".join(f"<p>{_linkify_escaped(p)}</p>" for p in paragraphs)
    return f'<div class="lead">{ps}</div>'


def _bullets_block(items: list[str], empty_msg: str) -> str:
    if not items:
        return f'<p class="muted-box">{html.escape(empty_msg)}</p>'
    lis = "".join(f"<li>{_linkify_escaped(b)}</li>" for b in items)
    return f'<ul class="brief-bullets">{lis}</ul>'


def _glance_block(glance: dict[str, str], extra: list[tuple[str, str]]) -> str:
    if not glance and not extra:
        return '<div class="muted-box">本日暂无市场一览供数。</div>'
    parts: list[str] = ['<div class="glance-grid">']
    for k in GLANCE_KEYS_ORDER:
        if k not in glance:
            continue
        wide = " glance-wide" if k == "大宗" else ""
        parts.append(
            f'<div class="glance-item{wide}"><div class="gl-label">{html.escape(k)}</div>'
            f"<p>{_linkify_escaped(glance[k])}</p></div>"
        )
    for lb, tx in extra:
        parts.append(
            f'<div class="glance-item"><div class="gl-label">{html.escape(lb)}</div>'
            f"<p>{_linkify_escaped(tx)}</p></div>"
        )
    parts.append("</div>")
    return "".join(parts)


def _cal_block(title: str, rows: list[dict[str, str]]) -> str:
    if not rows:
        return f'<p class="muted-box">本日暂无{html.escape(title)}。</p>'
    lis = []
    for r in rows:
        tl = html.escape(r["time_local"])
        ti = html.escape(r["title"])
        extra = ""
        if r.get("country"):
            extra = f" · {html.escape(r['country'])}"
        lis.append(f'<li><span class="t">{tl}</span><span>{ti}{extra}</span></li>')
    return f'<ul class="cal-list">{"".join(lis)}</ul>'


def render_professional_html(
    doc: BriefingDocument,
    view: ProfessionalMergedView,
    *,
    watermark_text: str | None,
    footer_line: str | None,
    issues: list[BriefingIssue],
) -> str:
    title = html.escape(doc.title)
    date = html.escape(doc.meta.date)
    tz = html.escape(doc.meta.timezone)
    sub = f"专业版 · {date} · {tz}"

    wt = (watermark_text or "").strip()
    wm_inner = f'<span class="wm-inner">{html.escape(wt)}</span>' if wt else ""

    left_lb = html.escape(view.header_meta.get("left_label", "模式"))
    left_v = html.escape(view.header_meta.get("left_value", "专业版"))
    right_lb = html.escape(view.header_meta.get("right_label", "版本"))
    right_v = html.escape(view.header_meta.get("right_value", doc.meta.version))

    disc = html.escape(doc.disclaimer)
    foot_extra = footer_line.strip() if footer_line else ""
    foot_html = html.escape(foot_extra) if foot_extra else ""

    issues_html = ""
    if issues:
        lis = []
        for i in issues:
            c = html.escape(i.code)
            s = html.escape(i.summary)
            lis.append(f"<li><strong>{c}</strong> — {s}</li>")
        lines = "".join(lis)
        issues_html = (
            f'<div class="issues-box"><p><strong>本期 issues</strong></p><ul>{lines}</ul></div>'
        )

    inner = f"""
    <div class="page-watermark-layer" aria-hidden="true">{wm_inner}</div>
    <div class="header">
      <div class="header-watermark">晨报</div>
      <div class="header-title">{title}</div>
      <p class="header-sub">{html.escape(sub)}</p>
      <div class="audio-pill">
        <button type="button" disabled>收听语音晨报（占位）</button>
      </div>
      <div class="header-info">
        <div class="info-item">
          <span class="info-label">{left_lb}</span>
          <span class="info-value">{left_v}</span>
        </div>
        <div class="info-item">
          <span class="info-label">{right_lb}</span>
          <span class="info-value">{right_v}</span>
        </div>
      </div>
    </div>
    <div class="content">
      <div class="section-head"><span class="name">市场快照</span></div>
      {_snapshot_block(view.market_snapshot)}
      <div class="section-head"><span class="name">隔夜综述</span></div>
      {_lead_block(view.overnight_paragraphs)}
      <div class="section-head"><span class="name">国际要闻</span></div>
      {_bullets_block(view.international_news, "本栏暂无国际要闻。")}
      <div class="section-head"><span class="name">大中华新闻</span></div>
      {_bullets_block(view.greater_china_news, "本栏暂无大中华新闻。")}
      <div class="section-head"><span class="name">市场一览</span></div>
      {_glance_block(view.market_glance, view.market_glance_extra)}
      <div class="section-head"><span class="name">经济数据日程（北京时间）</span></div>
      {_cal_block("经济数据日程", view.calendar_macro)}
      <div class="section-head"><span class="name">央行与政府动态</span></div>
      {_cal_block("政央动态", view.calendar_policy)}
    </div>
    <div class="footer">
      <div class="footer-content">
        {disc}
        {f"<br />{foot_html}" if foot_html else ""}
      </div>
      {issues_html}
    </div>
    """

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <style>
{_PROFESSIONAL_CSS}
  </style>
</head>
<body>
  <div class="container">
{inner}
  </div>
</body>
</html>
"""
