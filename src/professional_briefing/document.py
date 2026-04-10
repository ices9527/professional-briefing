from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class BriefingMeta:
    date: str
    timezone: str
    version: str


@dataclass(frozen=True, slots=True)
class BriefingIssue:
    code: str
    summary: str


@dataclass(frozen=True, slots=True)
class BriefingDocument:
    meta: BriefingMeta
    title: str
    bullets: list[str]
    disclaimer: str
    issues: list[BriefingIssue]


def from_json(data: dict[str, Any]) -> BriefingDocument:
    meta = data["meta"]
    issues = data.get("issues", [])
    return BriefingDocument(
        meta=BriefingMeta(
            date=str(meta["date"]),
            timezone=str(meta.get("timezone") or "Asia/Shanghai"),
            version=str(meta["version"]),
        ),
        title=str(data["title"]),
        bullets=[str(x) for x in (data.get("bullets") or [])],
        disclaimer=str(data["disclaimer"]),
        issues=[BriefingIssue(code=str(i["code"]), summary=str(i["summary"])) for i in issues],
    )
