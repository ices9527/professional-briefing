from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SIDECAR_SCHEMA_V0 = "briefing-sidecar.v0"


def sidecar_path_for(document_json: Path) -> Path:
    return document_json.with_name(f"{document_json.stem}.sidecar.json")


def build_sidecar_v0(
    *,
    featured_image_url: str | None,
    featured_image_source: str | None,
) -> dict[str, Any]:
    return {
        "schema": SIDECAR_SCHEMA_V0,
        "featured_image_url": featured_image_url,
        "featured_image_source": featured_image_source,
    }


def load_featured_image_url(sidecar_path: Path) -> str | None:
    if not sidecar_path.is_file():
        return None
    try:
        data: dict[str, Any] = json.loads(sidecar_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    raw = data.get("featured_image_url")
    if not isinstance(raw, str):
        return None
    url = raw.strip()
    return url or None
