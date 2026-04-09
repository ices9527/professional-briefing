from __future__ import annotations

from pathlib import Path

from professional_briefing.errors import ERROR_SPECS, ErrorCode


def test_error_specs_cover_required_codes() -> None:
    required = {
        ErrorCode.VALIDATION_FAILED,
        ErrorCode.RENDER_FAILED,
        ErrorCode.FEISHU_SEND_FAILED,
        ErrorCode.FEISHU_PARTIAL_FAILURE,
        ErrorCode.PIPELINE_ABORTED,
    }
    assert required.issubset(set(ERROR_SPECS.keys()))


def test_error_codes_doc_and_code_stay_in_sync() -> None:
    doc_path = Path(__file__).resolve().parents[1] / "docs" / "briefing-error-codes.md"
    text = doc_path.read_text(encoding="utf-8")

    codes_in_doc: set[str] = set()
    for line in text.splitlines():
        line = line.strip()
        if not (line.startswith("|") and line.endswith("|")):
            continue
        if line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells:
            continue
        if cells[0] == "code":
            continue
        codes_in_doc.add(cells[0])

    codes_in_code = {code.value for code in ERROR_SPECS.keys()}
    assert codes_in_doc == codes_in_code
