# 配置分层原则（6.1 预备）

目标：让「人工只动配置层」成立，并避免密钥进入仓库。

## 推荐分层

- **版本库内**：非敏感默认值、可公开的配置文件（例如未来的 `config/*.yaml`；从 EPIC-1 起按需引入）
- **环境变量 / Secrets**：密钥、Webhook、API Key 等敏感值，使用 `BRIEFING_*` 命名空间

## GitHub Actions（`briefing-daily`）

在仓库 **Settings → Secrets and variables → Actions** 中配置 **Secrets**（名称与 `.env.example` 一致，无 `BRIEFING_` 前缀省略）：

| Secret | 用途 |
|--------|------|
| `BRIEFING_ALPHAVANTAGE_API_KEY` | Alpha Vantage `NEWS_SENTIMENT` |
| `BRIEFING_LLM_BASE_URL` | OpenAI 兼容 Chat Completions 根 URL（如 `https://api.openai.com/v1`） |
| `BRIEFING_LLM_API_KEY` | LLM 密钥 |
| `BRIEFING_LLM_MODEL` | 模型名 |
| `BRIEFING_FEISHU_APP_ID` | 飞书应用 App ID |
| `BRIEFING_FEISHU_APP_SECRET` | 飞书应用 Secret |
| `BRIEFING_FEISHU_CHAT_IDS` | 逗号分隔群 `chat_id` |
| `BRIEFING_FINNHUB_API_KEY` | **EPIC-11 市场快照**：Finnhub REST（国际链主源）；见 [`epic-11-professional-edition-briefing.md`](epic-11-professional-edition-briefing.md) §5.0.4；**独立 workflow** `pro-market-snapshot-daily.yml` 已注入 |

配图 **无** 单独 Secrets：由 compose 写入的 **`*.sidecar.json`**（RSS HTTPS `enclosure`）或 workflow 中 **`send --image-url`**（若你自行在 `briefing-daily.yml` 增加该参数）提供。详见 [`epic-2.md`](epic-2.md) §5 Q2。

条数上限、央视开关、HTTP 超时等若需覆盖默认值，可在 **Variables** 中自行增设同名 `BRIEFING_*` 并在 workflow 的 `env:` 中引用（当前 workflow 未强制列出，与本地不设变量时行为一致）。

**仅调试 daily-gate（勿用于生产定时）**：设 `BRIEFING_DAILY_GATE_STRICT`=`false`（小写），则 **周末与香港假也会 `RUN`**。

- **推荐**：放在 **Actions → Variables**（与 `vars.*` 一致）。若日志里出现 `BRIEFING_DAILY_GATE_STRICT:` 后为空，多半是只建了 **Secrets** 而 workflow 曾只读 `vars`；当前 `briefing-daily.yml` 已支持 **`vars` 为空时回退 `secrets`**，但仍建议非敏感开关用 **Variables**。
- 本地：`.env` 中同名即可。

## EPIC-11（`render-professional`）

专业版 HTML 与标准版 **并行**：仍由 `compose` 产出 v0 JSON；另读 **供数 B**（默认路径 `demos/briefing.pro-payload.v0.json`，可用 `BRIEFING_PRO_PAYLOAD_PATH` 覆盖）。`briefing-daily` 在 `render` 之后会多一步 **Render professional HTML**。

| 变量 | 用途 |
|------|------|
| `BRIEFING_PRO_PAYLOAD_PATH` | B JSON 路径（相对仓库根或绝对路径） |
| `BRIEFING_PRO_CALENDAR_MACRO_MAX` | 宏观日程最多条数，默认 `5` |
| `BRIEFING_PRO_CALENDAR_POLICY_MAX` | 政央动态最多条数，默认 `5` |
| `BRIEFING_PRO_WATERMARK_TEXT` | 页内水印文案（可选） |
| `BRIEFING_PRO_FOOTER_LINE` | 页脚附加一行（可选） |
| `BRIEFING_PRO_OVERVIEW_LLM_SKIP` | 调试：跳过综述 LLM（`1`/`true`），生产勿长期开启 |
| `BRIEFING_PRO_OVERVIEW_MAX_RETRIES` | 综述 LLM 失败重试次数，默认 `2` |
| `BRIEFING_LLM_*` | 与 EPIC-2 共用，供隔夜综述调用 |
| `BRIEFING_FINNHUB_API_KEY` | 市场快照独立 workflow：Finnhub；与 `.env` / **Actions Secrets** 同名 |

### 市场快照（`pro-market-snapshot-daily.yml` + `update-market-snapshot`）

- **定时**：**22:00 UTC** ≈ **次日 06:00 Asia/Shanghai**，早于 `briefing-daily`（23:00 UTC）约 1 小时。
- **CLI**：`uv run python -m professional_briefing.cli update-market-snapshot`（可选 `--tickers`、`--pro-payload`、`--pro-schema`）。
- **与 `briefing-daily` 衔接**：两 workflow 各自 checkout，通过 **GitHub Actions `actions/cache`** 传递同一文件（默认 **`demos/briefing.pro-payload.v0.json`**）。**Cache key** 形如 `pro-briefing-payload-v0-Linux-YYYYMMDD`（`YYYYMMDD` 为 **UTC 日期**，与两 workflow 内 `date -u +%Y%m%d` 一致）。`briefing-daily` 在 **Render professional HTML** 前 **restore**；快照 workflow 在更新后 **save**。
- **Secrets**：`BRIEFING_FINNHUB_API_KEY`（国际链主源；大中华区以 AKShare / yfinance / 新浪为主，见 EPIC-11 **§5.0.4**）。
- **可选**：`BRIEFING_FINNHUB_REQUEST_INTERVAL_MS`（默认 `350`）控制相邻 Finnhub 请求间隔，减轻免费层限流。

详见 [`epic-11-professional-edition-briefing.md`](epic-11-professional-edition-briefing.md)。

## 约束

- 禁止提交真实密钥到仓库
- `.env.example` 只包含变量名与说明

