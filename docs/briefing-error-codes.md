# Briefing 错误码（对外短而诚实）

失败时**禁止**用虚构正文掩盖失败；只输出**短码 + 短说明**（可包含 `{detail}`），并将详细信息写入日志。

## 错误码表

| code | message_template | retryable | severity | action_hint | blame |
|---|---|---:|---|---|---|
| VALIDATION_FAILED | 输入校验失败：{detail} | false | error | 检查配置或输入数据后重试。 | config |
| RENDER_FAILED | 渲染失败：{detail} | false | error | 检查模板与渲染参数。 | code |
| FEISHU_SEND_FAILED | 飞书发送失败：{detail} | true | error | 检查网络、鉴权与权限后重试。 | external |
| FEISHU_PARTIAL_FAILURE | 飞书部分发送失败：{detail} | true | warn | 检查失败群组的 webhook/权限后重试该部分。 | external |
| PIPELINE_ABORTED | 流程已中止：{detail} | false | warn | 查看日志定位中止原因。 | unknown |

