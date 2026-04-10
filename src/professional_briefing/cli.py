from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv as _load_dotenv
except ImportError:  # pragma: no cover - venv 未同步依赖时仍可运行（需自行 export 变量）

    def _load_dotenv(_path: Path) -> None:
        return None


from professional_briefing.config import load_feishu_config
from professional_briefing.document import from_json
from professional_briefing.feishu_text import compose_feishu_text
from professional_briefing.pipeline import send_feishu_text_fanout
from professional_briefing.render import render_html
from professional_briefing.validate import validate_json_file


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def cmd_validate(args: argparse.Namespace) -> int:
    schema_path = Path(args.schema)
    json_path = Path(args.input)
    _, result = validate_json_file(json_path=json_path, schema_path=schema_path)
    if result.ok:
        print("OK")
        return 0
    for e in result.errors:
        print(e, file=sys.stderr)
    return 2


def cmd_render(args: argparse.Namespace) -> int:
    schema_path = Path(args.schema)
    json_path = Path(args.input)
    data, result = validate_json_file(json_path=json_path, schema_path=schema_path)
    if not result.ok or data is None:
        for e in result.errors:
            print(e, file=sys.stderr)
        return 2

    doc = from_json(data)
    html = render_html(doc)
    out = Path(args.out)
    out.write_text(html, encoding="utf-8")
    print(str(out))
    return 0


def cmd_send(args: argparse.Namespace) -> int:
    schema_path = Path(args.schema)
    json_path = Path(args.input)
    data, result = validate_json_file(json_path=json_path, schema_path=schema_path)
    if not result.ok or data is None:
        for e in result.errors:
            print(e, file=sys.stderr)
        return 2

    doc = from_json(data)
    text = compose_feishu_text(doc)
    cfg = load_feishu_config()

    print(f"将发送到 {len(cfg.chat_ids)} 个群")
    summary = send_feishu_text_fanout(cfg=cfg, doc=doc, text=text)
    for issue in summary.issues:
        print(f"[issue] {issue.code} {issue.summary}", file=sys.stderr)

    return 0 if summary.sent > 0 else 3


def cmd_e2e(args: argparse.Namespace) -> int:
    schema_path = Path(args.schema)
    json_path = Path(args.input)
    data, result = validate_json_file(json_path=json_path, schema_path=schema_path)
    if not result.ok or data is None:
        for e in result.errors:
            print(e, file=sys.stderr)
        return 2

    doc = from_json(data)

    html = render_html(doc)
    out_html = Path(args.out_html)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")

    text = compose_feishu_text(doc)
    cfg = load_feishu_config()
    print(f"将发送到 {len(cfg.chat_ids)} 个群")
    summary = send_feishu_text_fanout(cfg=cfg, doc=doc, text=text)
    for issue in summary.issues:
        print(f"[issue] {issue.code} {issue.summary}", file=sys.stderr)

    return 0 if summary.sent > 0 else 3


def build_parser() -> argparse.ArgumentParser:
    root = _repo_root()
    default_schema = root / "schemas" / "briefing-document.v0.json"
    default_example = root / "examples" / "briefing-document.v0.example.json"
    default_demo = root / "demos" / "briefing.v0.html"

    p = argparse.ArgumentParser(prog="professional-briefing")
    sub = p.add_subparsers(dest="cmd", required=True)

    pv = sub.add_parser("validate", help="Validate input JSON against schema")
    pv.add_argument("--schema", default=str(default_schema))
    pv.add_argument("--input", default=str(default_example))
    pv.set_defaults(fn=cmd_validate)

    pr = sub.add_parser("render", help="Render HTML from document")
    pr.add_argument("--schema", default=str(default_schema))
    pr.add_argument("--input", default=str(default_example))
    pr.add_argument("--out", default=str(default_demo))
    pr.set_defaults(fn=cmd_render)

    ps = sub.add_parser("send", help="Send Feishu text (fan-out)")
    ps.add_argument("--schema", default=str(default_schema))
    ps.add_argument("--input", default=str(default_example))
    ps.set_defaults(fn=cmd_send)

    pe = sub.add_parser("e2e", help="Validate + render + send")
    pe.add_argument("--schema", default=str(default_schema))
    pe.add_argument("--input", default=str(default_example))
    pe.add_argument("--out-html", default=str(default_demo))
    pe.set_defaults(fn=cmd_e2e)

    return p


def main(argv: list[str] | None = None) -> int:
    _load_dotenv(_repo_root() / ".env")
    p = build_parser()
    args = p.parse_args(argv)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
