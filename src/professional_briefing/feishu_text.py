from __future__ import annotations

from professional_briefing.document import BriefingDocument


def compose_feishu_text(doc: BriefingDocument) -> str:
    bullets = doc.bullets or ["本期无要点"]
    lines: list[str] = [doc.title, ""]
    for b in bullets:
        lines.append(f"- {b}")
    lines.extend(["", doc.disclaimer])
    return "\n".join(lines).strip() + "\n"
