"""P-09 Wave 3 — VDS launch theme registry verification."""

from __future__ import annotations

from pathlib import Path
from typing import Any

P09_LAUNCH_THEMES: tuple[str, ...] = ("editor-gray", "executive-hybrid")

THEME_FILES: dict[str, str] = {
    "editor-gray": "src/venruk/dashboard/web/src/vds/themes/editor-gray.css",
    "executive-hybrid": "src/venruk/dashboard/web/src/vds/themes/executive-hybrid.css",
}

THEME_INDEX_PATH = "src/venruk/dashboard/web/src/vds/themes/index.ts"
GLOBALS_CSS_PATH = "src/venruk/dashboard/web/src/app/globals.css"
LAYOUT_PATH = "src/venruk/dashboard/web/src/app/layout.tsx"


def verify_launch_themes(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    missing_files: list[str] = []
    for theme_id, rel_path in THEME_FILES.items():
        if not (root / rel_path).exists():
            missing_files.append(rel_path)

    index_text = (root / THEME_INDEX_PATH).read_text(encoding="utf-8")
    globals_text = (root / GLOBALS_CSS_PATH).read_text(encoding="utf-8")
    layout_text = (root / LAYOUT_PATH).read_text(encoding="utf-8")

    registered = [theme_id for theme_id in P09_LAUNCH_THEMES if f'"{theme_id}"' in index_text]
    imported = [theme_id for theme_id in P09_LAUNCH_THEMES if f"{theme_id}.css" in globals_text]
    bootstrapped = all(theme_id in layout_text for theme_id in P09_LAUNCH_THEMES)

    return {
        "schema": "launch-themes-verification/1.0",
        "themes_required": list(P09_LAUNCH_THEMES),
        "theme_files_missing": missing_files,
        "themes_registered": registered,
        "themes_imported_in_globals": imported,
        "bootstrap_includes_themes": bootstrapped,
        "all_themes_shipped": (
            len(missing_files) == 0
            and len(registered) == len(P09_LAUNCH_THEMES)
            and len(imported) == len(P09_LAUNCH_THEMES)
            and bootstrapped
        ),
    }
