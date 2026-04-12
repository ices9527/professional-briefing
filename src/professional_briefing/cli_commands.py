from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import httpx

from professional_briefing.compose_briefing import build_briefing_document_dict
from professional_briefing.config import (
    ProfessionalRenderEnv,
    finnhub_api_key,
    load_compose_config,
    load_feishu_config,
    load_llm_settings_for_professional_overview,
    load_professional_render_env,
)
from professional_briefing.document import BriefingDocument, BriefingIssue, from_json
from professional_briefing.errors import ERROR_SPECS, ErrorCode
from professional_briefing.feishu_text import compose_feishu_text
from professional_briefing.hk_calendar import should_run_daily_briefing
from professional_briefing.pipeline import send_feishu_rich_fanout, send_feishu_text_fanout
from professional_briefing.pro_market_snapshot import main_cli as main_update_market_snapshot
from professional_briefing.pro_overview_llm import (
    fallback_overview_paragraphs,
    generate_overnight_overview_paragraphs,
)
from professional_briefing.professional_merge import build_professional_view
from professional_briefing.professional_payload import load_professional_payload_dict
from professional_briefing.render import render_html
from professional_briefing.render_professional import render_professional_html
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


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _resolve_pro_paths(args: argparse.Namespace, root: Path) -> tuple[Path, Path, Path, Path]:
    v0_path = Path(args.v0)
    if not v0_path.is_absolute():
        v0_path = root / v0_path
    pro_payload_path = Path(args.pro_payload) if args.pro_payload else None
    env_pro = load_professional_render_env(root)
    if pro_payload_path is None:
        pro_payload_path = env_pro.pro_payload_path
    elif not pro_payload_path.is_absolute():
        pro_payload_path = root / pro_payload_path
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = root / out_path
    return v0_path, pro_payload_path, out_path, env_pro


def _overnight_narrative_and_issues(
    doc: BriefingDocument,
    pro_dict: dict[str, object],
    env_pro: ProfessionalRenderEnv,
) -> tuple[list[str], list[BriefingIssue]]:
    snap_raw = pro_dict.get("pro_market_snapshot")
    snap_list = snap_raw if isinstance(snap_raw, list) else []
    snap_rows = [x for x in snap_list if isinstance(x, dict)]
    llm_base, llm_key, llm_model, llm_timeout = load_llm_settings_for_professional_overview()

    if env_pro.overview_llm_skip:
        return fallback_overview_paragraphs(), [
            BriefingIssue(
                code=ErrorCode.PRO_OVERVIEW_LLM_SKIPPED.value,
                summary=ERROR_SPECS[ErrorCode.PRO_OVERVIEW_LLM_SKIPPED].message_template.format(
                    detail="BRIEFING_PRO_OVERVIEW_LLM_SKIP 已开启"
                ),
            )
        ]
    if not llm_base or not llm_key or not llm_model:
        return fallback_overview_paragraphs(), [
            BriefingIssue(
                code=ErrorCode.PRO_OVERVIEW_LLM_FAILED.value,
                summary=ERROR_SPECS[ErrorCode.PRO_OVERVIEW_LLM_FAILED].message_template.format(
                    detail="缺少 BRIEFING_LLM_BASE_URL / BRIEFING_LLM_API_KEY / BRIEFING_LLM_MODEL"
                ),
            )
        ]
    with httpx.Client() as client:
        paras, err = generate_overnight_overview_paragraphs(
            client,
            base_url=llm_base,
            api_key=llm_key,
            model=llm_model,
            timeout_s=llm_timeout,
            bullets=doc.bullets,
            snapshot_rows=snap_rows,
            max_retries=env_pro.overview_max_retries,
        )
    if paras is None:
        return fallback_overview_paragraphs(), [
            BriefingIssue(
                code=ErrorCode.PRO_OVERVIEW_LLM_FAILED.value,
                summary=ERROR_SPECS[ErrorCode.PRO_OVERVIEW_LLM_FAILED].message_template.format(
                    detail=err or "未知错误"
                ),
            )
        ]
    return paras, []


def cmd_render_professional(args: argparse.Namespace) -> int:
    root = _repo_root()
    v0_schema_path = Path(args.schema)
    pro_schema_path = Path(args.pro_schema)
    v0_path, pro_payload_path, out_path, env_pro = _resolve_pro_paths(args, root)

    v0_data, v0_result = validate_json_file(json_path=v0_path, schema_path=v0_schema_path)
    if not v0_result.ok or v0_data is None:
        _print_validation_errors(v0_result)
        return 2

    doc = from_json(v0_data)
    pro_schema = load_schema(pro_schema_path)
    pro_dict, pro_issues = load_professional_payload_dict(pro_payload_path, pro_schema)
    overnight, ov_issues = _overnight_narrative_and_issues(doc, pro_dict, env_pro)
    issues_out: list[BriefingIssue] = [*doc.issues, *pro_issues, *ov_issues]

    view = build_professional_view(
        doc,
        pro_dict,
        macro_max=env_pro.calendar_macro_max,
        policy_max=env_pro.calendar_policy_max,
        overnight_paragraphs=overnight,
    )
    html_out = render_professional_html(
        doc,
        view,
        watermark_text=env_pro.watermark_text,
        footer_line=env_pro.footer_line,
        issues=issues_out,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_out, encoding="utf-8")
    print(str(out_path))
    return 0


def cmd_update_market_snapshot(args: argparse.Namespace) -> int:
    root = _repo_root()
    tickers = Path(args.tickers)
    if not tickers.is_absolute():
        tickers = root / tickers
    env_pro = load_professional_render_env(root)
    payload = Path(args.pro_payload) if args.pro_payload else env_pro.pro_payload_path
    if not payload.is_absolute():
        payload = root / payload
    pro_schema = Path(args.pro_schema)
    if not pro_schema.is_absolute():
        pro_schema = root / pro_schema
    key = finnhub_api_key()
    return main_update_market_snapshot(
        tickers_yaml=tickers,
        payload_path=payload,
        pro_schema_path=pro_schema,
        finnhub_key=key,
    )


def cmd_daily_gate(_args: argparse.Namespace) -> int:
    run = should_run_daily_briefing()
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a", encoding="utf-8") as fh:
            fh.write(f"should_run={'true' if run else 'false'}\n")
    print("RUN" if run else "SKIP")
    return 0
