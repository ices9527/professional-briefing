from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Final


class ErrorCode(StrEnum):
    VALIDATION_FAILED = "VALIDATION_FAILED"
    RENDER_FAILED = "RENDER_FAILED"
    FEISHU_SEND_FAILED = "FEISHU_SEND_FAILED"
    FEISHU_PARTIAL_FAILURE = "FEISHU_PARTIAL_FAILURE"
    PIPELINE_ABORTED = "PIPELINE_ABORTED"
    RSS_FEED = "RSS_FEED"
    ALPHAVANTAGE = "ALPHAVANTAGE"
    LLM_TRANSLATE_SKIPPED = "LLM_TRANSLATE_SKIPPED"
    FEISHU_IMAGE_SKIPPED = "FEISHU_IMAGE_SKIPPED"
    FEISHU_RICH_FALLBACK = "FEISHU_RICH_FALLBACK"
    PROFESSIONAL_PAYLOAD_INVALID = "PROFESSIONAL_PAYLOAD_INVALID"
    PRO_OVERVIEW_LLM_FAILED = "PRO_OVERVIEW_LLM_FAILED"
    PRO_OVERVIEW_LLM_SKIPPED = "PRO_OVERVIEW_LLM_SKIPPED"


Severity = StrEnum(
    "Severity",
    {"INFO": "info", "WARN": "warn", "ERROR": "error"},
)
Blame = StrEnum(
    "Blame",
    {"CONFIG": "config", "CODE": "code", "EXTERNAL": "external", "UNKNOWN": "unknown"},
)


@dataclass(frozen=True, slots=True)
class ErrorSpec:
    code: ErrorCode
    message_template: str
    retryable: bool
    severity: Severity
    action_hint: str
    blame: Blame


ERROR_SPECS: Final[dict[ErrorCode, ErrorSpec]] = {
    ErrorCode.VALIDATION_FAILED: ErrorSpec(
        code=ErrorCode.VALIDATION_FAILED,
        message_template="输入校验失败：{detail}",
        retryable=False,
        severity=Severity.ERROR,
        action_hint="检查配置或输入数据后重试。",
        blame=Blame.CONFIG,
    ),
    ErrorCode.RENDER_FAILED: ErrorSpec(
        code=ErrorCode.RENDER_FAILED,
        message_template="渲染失败：{detail}",
        retryable=False,
        severity=Severity.ERROR,
        action_hint="检查模板与渲染参数。",
        blame=Blame.CODE,
    ),
    ErrorCode.FEISHU_SEND_FAILED: ErrorSpec(
        code=ErrorCode.FEISHU_SEND_FAILED,
        message_template="飞书发送失败：{detail}",
        retryable=True,
        severity=Severity.ERROR,
        action_hint="检查网络、鉴权与权限后重试。",
        blame=Blame.EXTERNAL,
    ),
    ErrorCode.FEISHU_PARTIAL_FAILURE: ErrorSpec(
        code=ErrorCode.FEISHU_PARTIAL_FAILURE,
        message_template="飞书部分发送失败：{detail}",
        retryable=True,
        severity=Severity.WARN,
        action_hint="检查失败群组的 webhook/权限后重试该部分。",
        blame=Blame.EXTERNAL,
    ),
    ErrorCode.PIPELINE_ABORTED: ErrorSpec(
        code=ErrorCode.PIPELINE_ABORTED,
        message_template="流程已中止：{detail}",
        retryable=False,
        severity=Severity.WARN,
        action_hint="查看日志定位中止原因。",
        blame=Blame.UNKNOWN,
    ),
    ErrorCode.RSS_FEED: ErrorSpec(
        code=ErrorCode.RSS_FEED,
        message_template="RSS：{detail}",
        retryable=True,
        severity=Severity.WARN,
        action_hint="检查 feed URL、网络与编码；单源失败不应阻断其它源。",
        blame=Blame.EXTERNAL,
    ),
    ErrorCode.ALPHAVANTAGE: ErrorSpec(
        code=ErrorCode.ALPHAVANTAGE,
        message_template="Alpha Vantage：{detail}",
        retryable=True,
        severity=Severity.WARN,
        action_hint="检查 API Key、限额与 topics；429/403 可稍后重试。",
        blame=Blame.EXTERNAL,
    ),
    ErrorCode.LLM_TRANSLATE_SKIPPED: ErrorSpec(
        code=ErrorCode.LLM_TRANSLATE_SKIPPED,
        message_template="LLM 翻译跳过：{detail}",
        retryable=False,
        severity=Severity.INFO,
        action_hint="该条国际要点已删除；检查 LLM 配置与单条输入。",
        blame=Blame.EXTERNAL,
    ),
    ErrorCode.FEISHU_IMAGE_SKIPPED: ErrorSpec(
        code=ErrorCode.FEISHU_IMAGE_SKIPPED,
        message_template="飞书配图跳过：{detail}",
        retryable=True,
        severity=Severity.WARN,
        action_hint="确认 URL 为 HTTPS、体积与格式；应用需 im:resource 等权限。",
        blame=Blame.EXTERNAL,
    ),
    ErrorCode.FEISHU_RICH_FALLBACK: ErrorSpec(
        code=ErrorCode.FEISHU_RICH_FALLBACK,
        message_template="飞书富文本降级：{detail}",
        retryable=True,
        severity=Severity.WARN,
        action_hint="已尝试改发纯文本；检查机器人发消息权限与 post 内容大小。",
        blame=Blame.EXTERNAL,
    ),
    ErrorCode.PROFESSIONAL_PAYLOAD_INVALID: ErrorSpec(
        code=ErrorCode.PROFESSIONAL_PAYLOAD_INVALID,
        message_template="专业版供数无效：{detail}",
        retryable=False,
        severity=Severity.ERROR,
        action_hint="检查 B JSON 路径与内容是否符合 schemas/briefing-professional.v0.json。",
        blame=Blame.CONFIG,
    ),
    ErrorCode.PRO_OVERVIEW_LLM_FAILED: ErrorSpec(
        code=ErrorCode.PRO_OVERVIEW_LLM_FAILED,
        message_template="专业版综述 LLM 失败：{detail}",
        retryable=True,
        severity=Severity.WARN,
        action_hint="检查 BRIEFING_LLM_* 与网络；页面已显示固定降级句。",
        blame=Blame.EXTERNAL,
    ),
    ErrorCode.PRO_OVERVIEW_LLM_SKIPPED: ErrorSpec(
        code=ErrorCode.PRO_OVERVIEW_LLM_SKIPPED,
        message_template="专业版综述 LLM 已跳过：{detail}",
        retryable=False,
        severity=Severity.INFO,
        action_hint="生产环境勿长期开启 BRIEFING_PRO_OVERVIEW_LLM_SKIP。",
        blame=Blame.CONFIG,
    ),
}
