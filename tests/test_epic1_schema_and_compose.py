from __future__ import annotations

import json
from pathlib import Path

from professional_briefing.document import from_json
from professional_briefing.feishu_text import compose_feishu_text
from professional_briefing.validate import load_schema, validate_data


def test_example_conforms_to_schema() -> None:
    root = Path(__file__).resolve().parents[1]
    schema = load_schema(root / "schemas" / "briefing-document.v0.json")
    data = json.loads(
        (root / "examples" / "briefing-document.v0.example.json").read_text(encoding="utf-8")
    )
    result = validate_data(data, schema)
    assert result.ok, result.errors


def test_compose_feishu_text_contains_disclaimer() -> None:
    root = Path(__file__).resolve().parents[1]
    data = json.loads(
        (root / "examples" / "briefing-document.v0.example.json").read_text(encoding="utf-8")
    )
    doc = from_json(data)
    text = compose_feishu_text(doc)
    assert doc.disclaimer in text


def test_compose_feishu_text_degrades_when_bullets_empty() -> None:
    root = Path(__file__).resolve().parents[1]
    data = json.loads(
        (root / "examples" / "briefing-document.v0.example.json").read_text(encoding="utf-8")
    )
    data["bullets"] = []
    doc = from_json(data)
    text = compose_feishu_text(doc)
    assert "本期无要点" in text
