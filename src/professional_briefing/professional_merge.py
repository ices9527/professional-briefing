from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from professional_briefing.constants_professional import GLANCE_KEYS_ORDER
from professional_briefing.document import BriefingDocument


def split_v0_bullets_by_prefix(bullets: list[str]) -> tuple[list[str], list[str]]:
    """【国际】/【国内】前缀拆解；无前缀条目不进入两栏。"""
    international: list[str] = []
    greater_china: list[str] = []
    for b in bullets:
        s = b.strip()
        if s.startswith("【国际】"):
            international.append(s.removeprefix("【国际】").strip())
        elif s.startswith("【国内】"):
            greater_china.append(s.removeprefix("【国内】").strip())
    return international, greater_china


def _pro_news_triggered(pns: dict[str, Any]) -> bool:
    """§5.7 D2：存在 pro_news_sections 且 international / greater_china 至少一侧为非空数组。"""
    int_v = pns.get("international")
    gc_v = pns.get("greater_china")
    int_ok = isinstance(int_v, list) and len(int_v) > 0
    gc_ok = isinstance(gc_v, list) and len(gc_v) > 0
    return int_ok or gc_ok


def _one_news_column(pns: dict[str, Any], key: str, v0_side: list[str]) -> list[str]:
    if key not in pns:
        return v0_side
    val = pns[key]
    if val is None:
        return v0_side
    if isinstance(val, list):
        return [str(x) for x in val]
    return v0_side


def resolve_news_columns(
    bullets: list[str],
    pro: dict[str, Any],
) -> tuple[list[str], list[str]]:
    """§5.7 D1 + D2：按栏要闻。"""
    v0_intl, v0_gc = split_v0_bullets_by_prefix(bullets)
    pns = pro.get("pro_news_sections")
    if not isinstance(pns, dict):
        return v0_intl, v0_gc
    if not _pro_news_triggered(pns):
        return v0_intl, v0_gc
    i2 = _one_news_column(pns, "international", v0_intl)
    g2 = _one_news_column(pns, "greater_china", v0_gc)
    return i2, g2


@dataclass
class ProfessionalMergedView:
    """供专业版 HTML 渲染的纯视图（已截断日历等）。"""

    international_news: list[str]
    greater_china_news: list[str]
    market_snapshot: list[dict[str, Any]] = field(default_factory=list)
    overnight_paragraphs: list[str] = field(default_factory=list)
    market_glance: dict[str, str] = field(default_factory=dict)
    market_glance_extra: list[tuple[str, str]] = field(default_factory=list)
    calendar_macro: list[dict[str, str]] = field(default_factory=list)
    calendar_policy: list[dict[str, str]] = field(default_factory=list)
    header_meta: dict[str, str] = field(default_factory=dict)


def _calendar_row_dict(it: dict[str, Any]) -> dict[str, str] | None:
    tl, ti = it.get("time_local"), it.get("title")
    if tl is None or ti is None:
        return None
    row: dict[str, str] = {"time_local": str(tl), "title": str(ti)}
    if it.get("country") is not None:
        row["country"] = str(it["country"])
    if it.get("importance") is not None:
        row["importance"] = str(it["importance"])
    return row


def _truncate_calendar(
    items: list[dict[str, Any]] | None,
    max_n: int,
) -> list[dict[str, str]]:
    if not items:
        return []
    out: list[dict[str, str]] = []
    for it in items[:max_n]:
        if isinstance(it, dict):
            row = _calendar_row_dict(it)
            if row is not None:
                out.append(row)
    return out


def _fixed_glance_dict(raw: Any) -> dict[str, str]:
    fixed: dict[str, str] = {}
    if not isinstance(raw, dict):
        return fixed
    for k in GLANCE_KEYS_ORDER:
        v = raw.get(k)
        if isinstance(v, str) and v.strip():
            fixed[k] = v.strip()
    return fixed


def _glance_extra_pairs(ex: Any) -> list[tuple[str, str]]:
    extra: list[tuple[str, str]] = []
    if not isinstance(ex, list):
        return extra
    for it in ex:
        if not isinstance(it, dict):
            continue
        lb, tx = it.get("label"), it.get("text")
        if isinstance(lb, str) and isinstance(tx, str) and lb.strip() and tx.strip():
            extra.append((lb.strip(), tx.strip()))
    return extra


def _glance_from_pro(pro: dict[str, Any]) -> tuple[dict[str, str], list[tuple[str, str]]]:
    return _fixed_glance_dict(pro.get("pro_market_glance")), _glance_extra_pairs(
        pro.get("pro_market_glance_extra")
    )


def _snapshot_from_pro(pro: dict[str, Any]) -> list[dict[str, Any]]:
    snap = pro.get("pro_market_snapshot")
    if not isinstance(snap, list):
        return []
    out: list[dict[str, Any]] = []
    for it in snap:
        if not isinstance(it, dict):
            continue
        if not it.get("name") or not it.get("price") or not it.get("source_attribution"):
            continue
        out.append(dict(it))
    return out


def _branding_header_meta(pro: dict[str, Any]) -> dict[str, str]:
    b = pro.get("branding")
    if not isinstance(b, dict):
        return {}
    keys = (
        ("header_meta_left_label", "left_label"),
        ("header_meta_left_value", "left_value"),
        ("header_meta_right_label", "right_label"),
        ("header_meta_right_value", "right_value"),
    )
    out: dict[str, str] = {}
    for json_k, short in keys:
        v = b.get(json_k)
        if isinstance(v, str) and v.strip():
            out[short] = v.strip()
    return out


def build_professional_view(
    doc: BriefingDocument,
    pro: dict[str, Any],
    *,
    macro_max: int,
    policy_max: int,
    overnight_paragraphs: list[str],
) -> ProfessionalMergedView:
    intl, gc = resolve_news_columns(doc.bullets, pro)
    glance, glance_x = _glance_from_pro(pro)
    macro_list = pro.get("pro_calendar_macro")
    policy_list = pro.get("pro_calendar_policy")
    macro_src = macro_list if isinstance(macro_list, list) else None
    policy_src = policy_list if isinstance(policy_list, list) else None
    return ProfessionalMergedView(
        international_news=intl,
        greater_china_news=gc,
        market_snapshot=_snapshot_from_pro(pro),
        overnight_paragraphs=list(overnight_paragraphs),
        market_glance=glance,
        market_glance_extra=glance_x,
        calendar_macro=_truncate_calendar(macro_src, macro_max),
        calendar_policy=_truncate_calendar(policy_src, policy_max),
        header_meta=_branding_header_meta(pro),
    )
