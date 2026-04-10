# professional-briefing

专业晨报工程化项目（EPIC 驱动）。

## 开发环境

- Python：**≥ 3.12**（CI 以 3.12 为基准；本机可使用更高版本）
- 依赖管理：[`uv`](https://docs.astral.sh/uv/)

## 快速开始（本地）

1) 安装 uv（任选其一）

- 参考官方文档安装：`https://docs.astral.sh/uv/`

2) 安装依赖

```bash
uv sync
```

3) 运行质量门禁

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

## EPIC-1（MVP）：契约→HTML→飞书文本

### 准备环境变量（本机 `.env` 或系统环境变量）

- `BRIEFING_FEISHU_APP_ID`
- `BRIEFING_FEISHU_APP_SECRET`
- `BRIEFING_FEISHU_CHAT_IDS=oc_xxx,oc_yyy`
- `BRIEFING_FEISHU_RATE_LIMIT_MS=300`（可选，默认 300）

### 一条命令跑通 E2E

```bash
uv run python -m professional_briefing.cli e2e
```

默认使用：

- schema：`schemas/briefing-document.v0.json`
- example：`examples/briefing-document.v0.example.json`
- 输出 HTML：`demos/briefing.v0.html`

## CI

本项目的 CI 在 **GitHub Actions 云端**运行（非本机）。




