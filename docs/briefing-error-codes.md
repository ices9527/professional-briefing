# Briefing 错误码（对外短而诚实）

失败时**禁止**用虚构正文掩盖失败；只输出**短码 + 短说明**（可包含 `{detail}`），并将详细信息写入日志。

## 错误码表

| code | message_template | retryable | severity | action_hint | blame |
|---|---|---:|---|---|---|
| ALPHAVANTAGE | Alpha Vantage：{detail} | true | warn | 检查 API Key、限额与 topics；429/403 可稍后重试。 | external |
| FEISHU_IMAGE_SKIPPED | 飞书配图跳过：{detail} | true | warn | 确认 URL 为 HTTPS、体积与格式；应用需 im:resource 等权限。 | external |
| FEISHU_PARTIAL_FAILURE | 飞书部分发送失败：{detail} | true | warn | 检查失败群组的 webhook/权限后重试该部分。 | external |
| FEISHU_RICH_FALLBACK | 飞书富文本降级：{detail} | true | warn | 已尝试改发纯文本；检查机器人发消息权限与 post 内容大小。 | external |
| FEISHU_SEND_FAILED | 飞书发送失败：{detail} | true | error | 检查网络、鉴权与权限后重试。 | external |
| LLM_TRANSLATE_SKIPPED | LLM 翻译跳过：{detail} | false | info | 该条国际要点已删除；检查 LLM 配置与单条输入。 | external |
| PIPELINE_ABORTED | 流程已中止：{detail} | false | warn | 查看日志定位中止原因。 | unknown |
| PROFESSIONAL_PAYLOAD_INVALID | 专业版供数无效：{detail} | false | error | 检查 B JSON 路径与内容是否符合 schemas/briefing-professional.v0.json。 | config |
| PRO_OVERVIEW_LLM_FAILED | 专业版综述 LLM 失败：{detail} | true | warn | 检查 BRIEFING_LLM_* 与网络；页面已显示固定降级句。 | external |
| PRO_OVERVIEW_LLM_SKIPPED | 专业版综述 LLM 已跳过：{detail} | false | info | 生产环境勿长期开启 BRIEFING_PRO_OVERVIEW_LLM_SKIP。 | config |
| RENDER_FAILED | 渲染失败：{detail} | false | error | 检查模板与渲染参数。 | code |
| RSS_FEED | RSS：{detail} | true | warn | 检查 feed URL、网络与编码；单源失败不应阻断其它源。 | external |
| VALIDATION_FAILED | 输入校验失败：{detail} | false | error | 检查配置或输入数据后重试。 | config |
