from __future__ import annotations

from professional_briefing.pipeline import resolve_effective_image_url


def test_cli_override_beats_sidecar_and_env() -> None:
    assert (
        resolve_effective_image_url(
            "https://cli/x.png",
            "https://side/y.png",
            "https://env/z.png",
        )
        == "https://cli/x.png"
    )


def test_sidecar_beats_env_when_no_cli() -> None:
    assert (
        resolve_effective_image_url(
            None,
            "https://side/y.png",
            "https://env/z.png",
        )
        == "https://side/y.png"
    )


def test_env_fallback() -> None:
    assert resolve_effective_image_url(None, None, "https://env/z.png") == "https://env/z.png"


def test_empty_cli_means_no_url() -> None:
    assert resolve_effective_image_url("", "https://side/y.png", "https://env/z.png") is None
