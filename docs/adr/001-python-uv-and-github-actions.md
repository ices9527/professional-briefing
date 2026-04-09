# ADR-001：Python + uv + GitHub Actions（仅云端 CI）

## Status

Accepted

## 背景

本项目希望以最小的工程基座支持持续迭代，并保证本地与 CI 的一致性，同时避免自建 CI 机器带来的维护成本与安全风险。

## 决策

- 语言：Python（项目标准 **≥3.12**）
- 依赖管理：uv（提交 `uv.lock` 以提高可复现性）
- CI：仅使用 GitHub Actions（runner：`ubuntu-latest`）
- 质量门禁：ruff（lint + format）与 pytest

## 后果

- 本地与 CI 通过 `uv sync`/`uv run ...` 保持一致
- **半年内不自建机**；CI 能力以 GitHub 托管 runner 为上限
- 若未来 `ubuntu-latest` 漂移导致不稳定，可改为固定到某个 Ubuntu LTS 版本

