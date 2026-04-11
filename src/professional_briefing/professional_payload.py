from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from professional_briefing.document import BriefingIssue
from professional_briefing.errors import ERROR_SPECS, ErrorCode
from professional_briefing.validate import validate_data


def load_professional_payload_dict(
    path: Path,
    schema: dict[str, Any],
) -> tuple[dict[str, Any], list[BriefingIssue]]:
    """读取 B；JSON 或 schema 失败时返回 {} 并附带 issue（不抛异常）。"""
    issues: list[BriefingIssue] = []
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as e:
        spec = ERROR_SPECS[ErrorCode.PROFESSIONAL_PAYLOAD_INVALID]
        issues.append(
            BriefingIssue(
                code=ErrorCode.PROFESSIONAL_PAYLOAD_INVALID.value,
                summary=spec.message_template.format(detail=f"无法读取供数文件：{e}"),
            )
        )
        return {}, issues
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        spec = ERROR_SPECS[ErrorCode.PROFESSIONAL_PAYLOAD_INVALID]
        issues.append(
            BriefingIssue(
                code=ErrorCode.PROFESSIONAL_PAYLOAD_INVALID.value,
                summary=spec.message_template.format(detail=str(e)),
            )
        )
        return {}, issues
    if not isinstance(data, dict):
        spec = ERROR_SPECS[ErrorCode.PROFESSIONAL_PAYLOAD_INVALID]
        issues.append(
            BriefingIssue(
                code=ErrorCode.PROFESSIONAL_PAYLOAD_INVALID.value,
                summary=spec.message_template.format(detail="根节点须为 JSON 对象"),
            )
        )
        return {}, issues
    result = validate_data(data, schema)
    if not result.ok:
        detail = result.errors[0] if result.errors else "未知校验错误"
        spec = ERROR_SPECS[ErrorCode.PROFESSIONAL_PAYLOAD_INVALID]
        issues.append(
            BriefingIssue(
                code=ErrorCode.PROFESSIONAL_PAYLOAD_INVALID.value,
                summary=spec.message_template.format(detail=detail),
            )
        )
        return {}, issues
    return data, issues
