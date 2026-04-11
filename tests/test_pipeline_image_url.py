from __future__ import annotations

from professional_briefing.pipeline import resolve_effective_image_url


def test_cli_override_beats_sidecar() -> None:
    assert (
        resolve_effective_image_url(
            "https://cli/x.png",
            "https://side/y.png",
        )
        == "https://cli/x.png"
    )


def test_sidecar_when_no_cli() -> None:
    assert resolve_effective_image_url(None, "https://side/y.png") == "https://side/y.png"


def test_no_url_when_missing_both() -> None:
    assert resolve_effective_image_url(None, None) is None


def test_empty_cli_means_no_url() -> None:
    assert resolve_effective_image_url("", "https://side/y.png") is None
