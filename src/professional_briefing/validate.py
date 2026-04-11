from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

from professional_briefing.errors import ERROR_SPECS, ErrorCode


@dataclass(frozen=True, slots=True)
class ValidationResult:
    ok: bool
    errors: list[str]


def load_schema(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_data(data: dict[str, Any], schema: dict[str, Any]) -> ValidationResult:
    v = Draft202012Validator(schema)
    errs = sorted(v.iter_errors(data), key=lambda e: e.path)
    if not errs:
        return ValidationResult(ok=True, errors=[])
    formatted = []
    for e in errs:
        where = "/".join(str(p) for p in e.path)
        formatted.append(f"{where or '<root>'}: {e.message}")
    return ValidationResult(ok=False, errors=formatted)


def _load_json_or_validation_error(
    json_path: Path,
) -> tuple[dict[str, Any] | None, ValidationResult | None]:
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        msg = ERROR_SPECS[ErrorCode.VALIDATION_FAILED].message_template.format(detail=str(e))
        return None, ValidationResult(ok=False, errors=[msg])
    return data, None


def _schema_fail_result(result: ValidationResult) -> ValidationResult:
    msg = ERROR_SPECS[ErrorCode.VALIDATION_FAILED].message_template.format(detail=result.errors[0])
    return ValidationResult(ok=False, errors=[msg, *result.errors[1:]])


def validate_json_file(
    json_path: Path, schema_path: Path
) -> tuple[dict[str, Any] | None, ValidationResult]:
    data, load_err = _load_json_or_validation_error(json_path)
    if load_err is not None:
        return data, load_err
    assert data is not None

    schema = load_schema(schema_path)
    result = validate_data(data, schema)
    if result.ok:
        return data, result

    return data, _schema_fail_result(result)
