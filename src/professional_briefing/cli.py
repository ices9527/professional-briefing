from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv as _load_dotenv
except ImportError:  # pragma: no cover - venv 未同步依赖时仍可运行（需自行 export 变量）

    def _load_dotenv(_path: Path, **_kw: object) -> None:
        return None


import httpx

from professional_briefing.compose_briefing import build_briefing_document_dict
from professional_briefing.config import load_compose_config, load_feishu_config
from professional_briefing.document import from_json
from professional_briefing.feishu_text import compose_feishu_text
from professional_briefing.hk_calendar import should_run_daily_briefing
from professional_briefing.pipeline import send_feishu_rich_fanout, send_feishu_text_fanout
from professional_briefing.render import render_html
from professional_briefing.sidecar import load_featured_image_url, sidecar_path_for
from professional_briefing.validate import load_schema, validate_data, validate_json_file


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
    sidecar_img = load_featured_image_url(sidecar_path_for(json_path))
    if args.text_only:
        summary = send_feishu_text_fanout(cfg=cfg, doc=doc, text=text)
    else:
        summary = send_feishu_rich_fanout(
            cfg=cfg,
            doc=doc,
            text=text,
            image_url_override=args.image_url,
            sidecar_image_url=sidecar_img,
        )
    for issue in summary.issues:
        print(f"[issue] {issue.code} {issue.summary}", file=sys.stderr)

    return 0 if summary.sent > 0 else 3


def cmd_compose(args: argparse.Namespace) -> int:
    schema_path = Path(args.schema)
    out_path = Path(args.out)
    cfg = load_compose_config()
    with httpx.Client() as client:
        data, sidecar = build_briefing_document_dict(client, cfg)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    sc_path = sidecar_path_for(out_path)
    sc_path.write_text(json.dumps(sidecar, ensure_ascii=False, indent=2), encoding="utf-8")
    print(str(out_path))
    print(str(sc_path))

    if not args.no_validate:
        schema = load_schema(schema_path)
        result = validate_data(data, schema)
        if not result.ok:
            for e in result.errors:
                print(e, file=sys.stderr)
            return 2
    return 0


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
    sidecar_img = load_featured_image_url(sidecar_path_for(json_path))
    if args.text_only:
        summary = send_feishu_text_fanout(cfg=cfg, doc=doc, text=text)
    else:
        summary = send_feishu_rich_fanout(
            cfg=cfg,
            doc=doc,
            text=text,
            image_url_override=args.image_url,
            sidecar_image_url=sidecar_img,
        )
    for issue in summary.issues:
        print(f"[issue] {issue.code} {issue.summary}", file=sys.stderr)

    return 0 if summary.sent > 0 else 3


def cmd_daily_gate(_args: argparse.Namespace) -> int:
    run = should_run_daily_briefing()
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as fh:
            fh.write(f"should_run={'true' if run else 'false'}\n")
    print("RUN" if run else "SKIP")
    return 0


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

    ps = sub.add_parser(
        "send",
        help="Send Feishu fan-out (默认富文本 post，可配图；可用 --text-only 纯文本)",
    )
    ps.add_argument("--schema", default=str(default_schema))
    ps.add_argument("--input", default=str(default_example))
    ps.add_argument(
        "--text-only",
        action="store_true",
        help="仅发送 text 消息，不使用富文本 post",
    )
    ps.add_argument(
        "--image-url",
        default=None,
        help="HTTPS 配图，优先于同 stem 的 *.sidecar.json 与 BRIEFING_FALLBACK_IMAGE_URL",
    )
    ps.set_defaults(fn=cmd_send)

    pe = sub.add_parser("e2e", help="Validate + render + send")
    pe.add_argument("--schema", default=str(default_schema))
    pe.add_argument("--input", default=str(default_example))
    pe.add_argument("--out-html", default=str(default_demo))
    pe.add_argument("--text-only", action="store_true", help="发送阶段仅用纯文本")
    pe.add_argument("--image-url", default=None, help="发送阶段配图 URL（HTTPS），覆盖环境变量")
    pe.set_defaults(fn=cmd_e2e)

    pc = sub.add_parser(
        "compose",
        help="Compose v0 JSON + 同 stem 的 .sidecar.json（RSS HTTPS enclosure 配图元数据）",
    )
    pc.add_argument("--schema", default=str(default_schema))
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

    pg = sub.add_parser(
        "daily-gate",
        help=(
            "CI：默认仅工作日且非香港假则 should_run=true；"
            "BRIEFING_DAILY_GATE_STRICT=false 时不拦周末与节假日"
        ),
    )
    pg.set_defaults(fn=cmd_daily_gate)

    return p


def main(argv: list[str] | None = None) -> int:
    # override=True：避免 shell 里残留的 export盖住仓库根 .env（常见于改 URL 后仍走旧 endpoint）
    _load_dotenv(_repo_root() / ".env", override=True)
    p = build_parser()
    args = p.parse_args(argv)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
