from __future__ import annotations

import json
from pathlib import Path

import pytest

from professional_briefing.document import BriefingDocument, BriefingIssue, BriefingMeta
from professional_briefing.pro_overview_llm import _split_paragraphs, fallback_overview_paragraphs
from professional_briefing.professional_merge import (
    build_professional_view,
    resolve_news_columns,
    split_v0_bullets_by_prefix,
)
from professional_briefing.professional_payload import load_professional_payload_dict
from professional_briefing.render_professional import render_professional_html
from professional_briefing.validate import load_schema, validate_data


def test_split_paragraphs_overview() -> None:
    assert _split_paragraphs("a\n\nb") == ["a", "b"]
    assert _split_paragraphs("single") == ["single"]


def test_fallback_overview_non_empty() -> None:
    paras = fallback_overview_paragraphs()
    assert len(paras) == 1
    assert "国际要闻" in paras[0]


def test_load_professional_example_payload_ok() -> None:
    root = Path(__file__).resolve().parents[1]
    schema = load_schema(root / "schemas" / "briefing-professional.v0.json")
    path = root / "examples" / "briefing-professional.v0.example.json"
    data, issues = load_professional_payload_dict(path, schema)
    assert not issues
    assert isinstance(data.get("pro_market_glance"), dict)


def test_professional_example_conforms_to_schema() -> None:
    root = Path(__file__).resolve().parents[1]
    schema = load_schema(root / "schemas" / "briefing-professional.v0.json")
    data = json.loads(
        (root / "examples" / "briefing-professional.v0.example.json").read_text(encoding="utf-8")
    )
    result = validate_data(data, schema)
    assert result.ok, result.errors


def test_empty_pro_json_conforms() -> None:
    root = Path(__file__).resolve().parents[1]
    schema = load_schema(root / "schemas" / "briefing-professional.v0.json")
    result = validate_data({}, schema)
    assert result.ok, result.errors


def test_split_v0_bullets_by_prefix() -> None:
    bullets = [
        "【国际】a https://x.com",
        "【国内】b",
        "no tag",
    ]
    i, g = split_v0_bullets_by_prefix(bullets)
    assert i == ["a https://x.com"]
    assert g == ["b"]


def test_resolve_news_d2_both_from_v0_when_no_nonempty_side() -> None:
    bullets = ["【国际】x", "【国内】y"]
    pro = {"pro_news_sections": {"international": [], "greater_china": []}}
    i, g = resolve_news_columns(bullets, pro)
    assert i == ["x"]
    assert g == ["y"]


def test_resolve_news_d2_trigger_mixed_columns() -> None:
    bullets = ["【国际】v0i", "【国内】v0g"]
    pro = {"pro_news_sections": {"international": None, "greater_china": ["from b"]}}
    i, g = resolve_news_columns(bullets, pro)
    assert i == ["v0i"]
    assert g == ["from b"]


def test_resolve_news_d2_intl_from_b_only() -> None:
    bullets = ["【国际】v0i", "【国内】v0g"]
    pro = {"pro_news_sections": {"international": ["b intl"]}}
    i, g = resolve_news_columns(bullets, pro)
    assert i == ["b intl"]
    assert g == ["v0g"]


def test_invalid_pro_payload_returns_empty_dict_and_issue(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    schema = load_schema(root / "schemas" / "briefing-professional.v0.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    data, issues = load_professional_payload_dict(bad, schema)
    assert data == {}
    assert len(issues) == 1
    assert issues[0].code == "PROFESSIONAL_PAYLOAD_INVALID"


def test_render_professional_html_smoke() -> None:
    doc = BriefingDocument(
        meta=BriefingMeta(date="2026-04-11", timezone="Asia/Shanghai", version="v0"),
        title="测试专业版",
        bullets=["【国际】i1", "【国内】g1"],
        disclaimer="免责声明测试。",
        issues=[],
    )
    view = build_professional_view(
        doc,
        {},
        macro_max=5,
        policy_max=5,
        overnight_paragraphs=["综述一段。"],
    )
    html = render_professional_html(
        doc,
        view,
        watermark_text=None,
        footer_line="页脚一行",
        issues=[],
    )
    assert "市场快照" in html
    assert "隔夜综述" in html
    assert "国际要闻" in html
    assert "大中华新闻" in html
    assert "市场一览" in html
    assert "经济数据日程" in html
    assert "央行与政府动态" in html
    assert "今日图表" not in html
    assert "综述一段" in html
    assert "页脚一行" in html


def test_render_professional_with_supply_blocks() -> None:
    doc = BriefingDocument(
        meta=BriefingMeta(date="2026-04-11", timezone="Asia/Shanghai", version="v0"),
        title="带供数",
        bullets=["【国际】https://example.com/x"],
        disclaimer="d",
        issues=[],
    )
    pro = {
        "pro_market_snapshot": [
            {
                "name": "测试指数",
                "price": "100",
                "change_pct": "+1.2%",
                "source_attribution": "来源A",
            }
        ],
        "pro_market_glance": {"美股": "美股文案"},
        "pro_calendar_macro": [{"time_local": "09:00", "title": "宏观事件"}],
        "pro_calendar_policy": [{"time_local": "10:00", "title": "政央事件", "country": "CN"}],
    }
    view = build_professional_view(
        doc,
        pro,
        macro_max=5,
        policy_max=5,
        overnight_paragraphs=["p1", "p2"],
    )
    html = render_professional_html(
        doc,
        view,
        watermark_text="水印字",
        footer_line=None,
        issues=[BriefingIssue(code="T", summary="issue one")],
    )
    assert "测试指数" in html
    assert "+1.2%" in html
    assert "美股文案" in html
    assert "宏观事件" in html
    assert "政央事件" in html
    assert "水印字" in html
    assert "issue one" in html
    assert "example.com" in html


@pytest.mark.parametrize(
    ("raw", "expect_ok"),
    [
        ('{"pro_market_glance": {"美股": "x"}}', True),
        ('{"pro_market_glance": {"bad_key": "x"}}', False),
    ],
)
def test_glance_extra_keys_rejected(raw: str, expect_ok: bool) -> None:
    root = Path(__file__).resolve().parents[1]
    schema = load_schema(root / "schemas" / "briefing-professional.v0.json")
    data = json.loads(raw)
    result = validate_data(data, schema)
    assert result.ok is expect_ok
