from __future__ import annotations

import os
import time
from datetime import UTC, datetime


def get_run_id() -> str:
    gha = os.getenv("GITHUB_RUN_ID")
    if gha:
        return f"GHA-{gha}"
    ts = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"local-{ts}"


def sleep_ms(ms: int) -> None:
    if ms <= 0:
        return
    time.sleep(ms / 1000.0)
