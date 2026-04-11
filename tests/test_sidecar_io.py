from __future__ import annotations

import json
from pathlib import Path

from professional_briefing.sidecar import load_featured_image_url, sidecar_path_for


def test_sidecar_path(tmp_path: Path) -> None:
    p = tmp_path / "out" / "briefing.daily.v0.json"
    assert sidecar_path_for(p) == tmp_path / "out" / "briefing.daily.v0.sidecar.json"


def test_load_featured_roundtrip(tmp_path: Path) -> None:
    doc = tmp_path / "x.json"
    sc = sidecar_path_for(doc)
    sc.write_text(
        json.dumps({"schema": "briefing-sidecar.v0", "featured_image_url": "https://i/a.png"}),
        encoding="utf-8",
    )
    assert load_featured_image_url(sc) == "https://i/a.png"
