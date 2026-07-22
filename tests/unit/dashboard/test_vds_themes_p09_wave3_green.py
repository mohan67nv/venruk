"""P-09 Wave 3 — Editor Gray + Executive Hybrid theme ship gate."""

from __future__ import annotations

from pathlib import Path

from venruk.product.launch.vds_themes import P09_LAUNCH_THEMES, THEME_FILES, verify_launch_themes


def test_launch_theme_css_files_exist() -> None:
    root = Path(".")
    for theme_id, rel_path in THEME_FILES.items():
        path = root / rel_path
        assert path.exists(), f"missing theme css for {theme_id}"
        text = path.read_text(encoding="utf-8")
        assert f'[data-theme="{theme_id}"]' in text


def test_launch_themes_registered_and_wired() -> None:
    result = verify_launch_themes(Path("."))
    assert result["schema"] == "launch-themes-verification/1.0"
    assert result["all_themes_shipped"] is True
    assert result["themes_registered"] == list(P09_LAUNCH_THEMES)
