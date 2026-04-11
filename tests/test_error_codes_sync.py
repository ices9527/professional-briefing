from __future__ import annotations

from pathlib import Path

from professional_briefing.errors import ERROR_SPECS, ErrorCode


def test_error_specs_cover_all_enum_values() -> None:
    assert set(ErrorCode) == set(ERROR_SPECS.keys())


def _parse_error_code_table_row(line: str) -> str | None:
    line = line.strip()
    if not (line.startswith("|") and line.endswith("|")):
        return None
    if line.startswith("|---"):
        return None
    cells = [c.strip() for c in line.strip("|").split("|")]
    if not cells or cells[0] == "code":
        return None
    return cells[0]


def _markdown_table_code_column(text: str) -> set[str]:
    codes: set[str] = set()
    for line in text.splitlines():
        cell = _parse_error_code_table_row(line)
        if cell is not None:
            codes.add(cell)
    return codes


def test_error_codes_doc_and_code_stay_in_sync() -> None:
    doc_path = Path(__file__).resolve().parents[1] / "docs" / "briefing-error-codes.md"
    text = doc_path.read_text(encoding="utf-8")

    codes_in_doc = _markdown_table_code_column(text)
    codes_in_code = {code.value for code in ERROR_SPECS.keys()}
    assert codes_in_doc == codes_in_code
