# 工程规范

| 项 | 目标 | 执行 |
|----|------|------|
| McCabe 圈复杂度 | **≤ 5** | Ruff `C901`，`pyproject.toml` 中 `[tool.ruff.lint.mccabe] max-complexity = 5` |
| 单函数物理行数 | **≤ 50**（`def` 至函数结束） | 当前由重构拆分满足；未配置自动行数 lint |

**测试覆盖率**：`pytest` 默认带 `pytest-cov`（见 `pyproject.toml` 的 `addopts`），当前 `--cov-fail-under=55`。
