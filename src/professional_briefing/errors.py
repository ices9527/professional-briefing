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
}
