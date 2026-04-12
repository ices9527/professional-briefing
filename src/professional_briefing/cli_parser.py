from __future__ import annotations

import argparse
from pathlib import Path

from professional_briefing.cli_commands import (
    cmd_compose,
    cmd_daily_gate,
    cmd_e2e,
    cmd_render,
    cmd_render_professional,
    cmd_send,
    cmd_update_market_snapshot,
    cmd_validate,
)


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _default_briefing_paths(root: Path) -> tuple[Path, Path, Path]:
    schema = root / "schemas" / "briefing-document.v0.json"
    example = root / "examples" / "briefing-document.v0.example.json"
    demo = root / "demos" / "briefing.v0.html"
    return schema, example, demo


def _add_validate_parser(sub: argparse._SubParsersAction, schema: Path, example: Path) -> None:
    pv = sub.add_parser("validate", help="Validate input JSON against schema")
    pv.add_argument("--schema", default=str(schema))
    pv.add_argument("--input", default=str(example))
    pv.set_defaults(fn=cmd_validate)


def _add_render_parser(
    sub: argparse._SubParsersAction,
    schema: Path,
    example: Path,
    demo: Path,
) -> None:
    pr = sub.add_parser("render", help="Render HTML from document")
    pr.add_argument("--schema", default=str(schema))
    pr.add_argument("--input", default=str(example))
    pr.add_argument("--out", default=str(demo))
    pr.set_defaults(fn=cmd_render)


def _add_send_parser(sub: argparse._SubParsersAction, schema: Path, example: Path) -> None:
    ps = sub.add_parser(
        "send",
        help="Send Feishu fan-out (默认富文本 post，可配图；可用 --text-only 纯文本)",
    )
    ps.add_argument("--schema", default=str(schema))
    ps.add_argument("--input", default=str(example))
    ps.add_argument(
        "--text-only",
        action="store_true",
        help="仅发送 text 消息，不使用富文本 post",
    )
    ps.add_argument(
        "--image-url",
        default=None,
        help="HTTPS 配图，优先于同 stem 的 *.sidecar.json（RSS enclosure 写入 sidecar）",
    )
    ps.set_defaults(fn=cmd_send)


def _add_e2e_parser(
    sub: argparse._SubParsersAction,
    schema: Path,
    example: Path,
    demo: Path,
) -> None:
    pe = sub.add_parser("e2e", help="Validate + render + send")
    pe.add_argument("--schema", default=str(schema))
    pe.add_argument("--input", default=str(example))
    pe.add_argument("--out-html", default=str(demo))
    pe.add_argument("--text-only", action="store_true", help="发送阶段仅用纯文本")
    pe.add_argument(
        "--image-url",
        default=None,
        help="发送阶段配图 URL（HTTPS），优先于 *.sidecar.json",
    )
    pe.set_defaults(fn=cmd_e2e)


def _add_compose_parser(sub: argparse._SubParsersAction, schema: Path, root: Path) -> None:
    pc = sub.add_parser(
        "compose",
        help="Compose v0 JSON + 同 stem 的 .sidecar.json（RSS HTTPS enclosure 配图元数据）",
    )
    pc.add_argument("--schema", default=str(schema))
    pc.add_argument(
        "--out",
        default=str(root / "demos" / "briefing.composed.v0.json"),
        help="Output JSON path",
    )
    pc.add_argument(
        "--no-validate",
        action="store_true",
        help="Skip JSON Schema validation after compose",
    )
    pc.set_defaults(fn=cmd_compose)


def _add_render_professional_parser(
    sub: argparse._SubParsersAction,
    root: Path,
    schema_v0: Path,
    example_v0: Path,
) -> None:
    pro_schema = root / "schemas" / "briefing-professional.v0.json"
    out_def = root / "demos" / "briefing.professional.v0.html"
    pp = sub.add_parser(
        "render-professional",
        help="合并 v0 + 专业供数 B，调用综述 LLM，输出专业版 HTML（EPIC-11）",
    )
    pp.add_argument("--schema", default=str(schema_v0), help="v0 BriefingDocument JSON Schema 路径")
    pp.add_argument("--v0", default=str(example_v0), help="已校验或可校验的 v0 JSON")
    pp.add_argument("--pro-schema", default=str(pro_schema), help="B 的 JSON Schema 路径")
    pp.add_argument(
        "--pro-payload",
        default=None,
        help=(
            "专业供数 B 路径；默认 BRIEFING_PRO_PAYLOAD_PATH 或 demos/briefing.pro-payload.v0.json"
        ),
    )
    pp.add_argument("--out", default=str(out_def), help="输出 HTML 路径")
    pp.set_defaults(fn=cmd_render_professional)


def _add_update_market_snapshot_parser(sub: argparse._SubParsersAction, root: Path) -> None:
    tickers_def = root / "config" / "pro-market-snapshot.tickers.yaml"
    pro_schema = root / "schemas" / "briefing-professional.v0.json"
    ps = sub.add_parser(
        "update-market-snapshot",
        help="US-E11-10：按 YAML 拉取行情并 Merge 写入 B 的 pro_market_snapshot",
    )
    ps.add_argument(
        "--tickers",
        default=str(tickers_def),
        help="标的 YAML 路径（默认同目录 config/pro-market-snapshot.tickers.yaml）",
    )
    ps.add_argument(
        "--pro-payload",
        default=None,
        help="供数 B 路径；默认 BRIEFING_PRO_PAYLOAD_PATH 或 demos/briefing.pro-payload.v0.json",
    )
    ps.add_argument("--pro-schema", default=str(pro_schema), help="B 的 JSON Schema 路径")
    ps.set_defaults(fn=cmd_update_market_snapshot)


def _add_daily_gate_parser(sub: argparse._SubParsersAction) -> None:
    pg = sub.add_parser(
        "daily-gate",
        help=(
            "CI：默认仅工作日且非香港假则 should_run=true；"
            "BRIEFING_DAILY_GATE_STRICT=false 时不拦周末与节假日"
        ),
    )
    pg.set_defaults(fn=cmd_daily_gate)


def build_parser() -> argparse.ArgumentParser:
    root = repo_root()
    schema, example, demo = _default_briefing_paths(root)
    p = argparse.ArgumentParser(prog="professional-briefing")
    sub = p.add_subparsers(dest="cmd", required=True)
    _add_validate_parser(sub, schema, example)
    _add_render_parser(sub, schema, example, demo)
    _add_send_parser(sub, schema, example)
    _add_e2e_parser(sub, schema, example, demo)
    _add_compose_parser(sub, schema, root)
    _add_render_professional_parser(sub, root, schema, example)
    _add_update_market_snapshot_parser(sub, root)
    _add_daily_gate_parser(sub)
    return p
