from __future__ import annotations

from pathlib import Path

try:
    from dotenv import load_dotenv as _load_dotenv
except ImportError:  # pragma: no cover - venv 未同步依赖时仍可运行（需自行 export 变量）

    def _load_dotenv(_path: Path) -> None:
        return None


from professional_briefing.cli_parser import build_parser, repo_root


def main(argv: list[str] | None = None) -> int:
    _load_dotenv(repo_root() / ".env")
    p = build_parser()
    args = p.parse_args(argv)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())
