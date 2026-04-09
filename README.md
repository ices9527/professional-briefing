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

## CI

本项目的 CI 在 **GitHub Actions 云端**运行（非本机）。




