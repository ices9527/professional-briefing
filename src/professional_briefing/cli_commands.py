from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import httpx

from professional_briefing.compose_briefing import build_briefing_document_dict
from professional_briefing.config import load_compose_config, load_feishu_config
from professional_briefing.document import from_json
from professional_briefing.feishu_text import compose_feishu_text
from professional_briefing.hk_calendar import should_run_daily_briefing
from professional_briefing.pipeline import send_feishu_rich_fanout, send_feishu_text_fanout
from professional_briefing.render import render_html
from professional_briefing.sidecar import load_featured_image_url, sidecar_path_for
from professional_briefing.validate import (
    ValidationResult,
    load_schema,
    validate_data,
    validate_json_file,
)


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


def _print_validation_errors(result: ValidationResult) -> None:
    for e in result.errors:
        print(e, file=sys.stderr)


def cmd_render(args: argparse.Namespace) -> int:
    schema_path = Path(args.schema)
    json_path = Path(args.input)
    data, result = validate_json_file(json_path=json_path, schema_path=schema_path)
    if not result.ok or data is None:
        _print_validation_errors(result)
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
        _print_validation_errors(result)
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
            _print_validation_errors(result)
            return 2
    return 0


def cmd_e2e(args: argparse.Namespace) -> int:
    json_path = Path(args.input)
    data, result = validate_json_file(
        json_path=json_path,
        schema_path=Path(args.schema),
    )
    if not result.ok or data is None:
        _print_validation_errors(result)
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
