"""ENG-0416 — Wallboard Renderer (Gen7, flag-gated: gen7_wallboard_renderer).

Displays organization-wide engineering dashboards for large-format displays.
Composes portfolio materialized views (ENG-0812) and presentation View DTOs —
high-contrast KPI tiles, no reasoning duplication.

Gated behind ``gen7_wallboard_renderer`` (default OFF).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

WALLBOARD_VERSION = "wallboard-renderer/1.0"
_FLAG = "gen7_wallboard_renderer"


class WallboardRendererError(Exception):
    """Raised on invalid org/view input."""


def _tile(label: str, value: str, *, accent: str = "neutral") -> dict[str, Any]:
    return {
        "label": label,
        "value": value,
        "accent": accent,
        "display": "large",
    }


def _tiles_from_view(view: dict[str, Any]) -> list[dict[str, Any]]:
    tiles: list[dict[str, Any]] = []
    for widget in view.get("widgets", []):
        wtype = str(widget.get("widget_type", widget.get("type", "")))
        if wtype not in {"kpi", "summary", "risk", "chart", "trend"}:
            continue
        label = str(widget.get("title") or widget.get("label") or widget.get("id", "Metric"))
        value = str(
            widget.get("value")
            or widget.get("score")
            or widget.get("count")
            or widget.get("total")
            or "—"
        )
        accent = "critical" if wtype == "risk" else "neutral"
        tiles.append(_tile(label, value, accent=accent))
    return tiles[:12]


class WallboardRenderer:
    """ENG-0416 — large-format org/fleet wallboard renderer."""

    ENG_ID = "ENG-0416"

    def __init__(
        self,
        project_root: Path | str,
        *,
        flags: Any | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        if flags is None:
            from venruk.engineering_os.feature_flags import FeatureFlagsRuntime

            flags = FeatureFlagsRuntime()
        self._flags = flags

    @property
    def enabled(self) -> bool:
        return self._flags.is_enabled(_FLAG)

    def _guard(self) -> None:
        if not self.enabled:
            raise PermissionError(
                f"Feature flag '{_FLAG}' is disabled — Wallboard Renderer unavailable"
            )

    def render_view(self, view: dict[str, Any]) -> dict[str, Any]:
        """Render a View DTO dict as a wallboard tile layout."""
        self._guard()
        if not view:
            raise WallboardRendererError("view payload is required")
        tiles = _tiles_from_view(view)
        return {
            "schema": WALLBOARD_VERSION,
            "eng_id": self.ENG_ID,
            "title": str(view.get("title", view.get("kind", "Engineering"))),
            "kind": str(view.get("kind", "engineering")),
            "tile_count": len(tiles),
            "tiles": tiles,
            "layout": "grid-4x3",
            "theme": "high-contrast",
        }

    def render_fleet(self, *, view_kind: str = "fleet") -> dict[str, Any]:
        """Render fleet wallboard from workspace view."""
        self._guard()
        from venruk.app.face_service import FaceService

        bundle = FaceService().build(self._root, persist=False)
        view = FaceService().render_view(bundle.workspace, view_kind, intelligence=bundle.intelligence)
        payload = self.render_view(view)
        payload["scope"] = "fleet"
        payload["content_hash"] = bundle.workspace.content_hash
        return payload

    def render_org(self, org_id: str) -> dict[str, Any]:
        """Render organization portfolio wallboard."""
        self._guard()
        if not org_id.strip():
            raise WallboardRendererError("org_id is required")
        from venruk.enterprise.portfolio import PortfolioManager

        portfolio = PortfolioManager(project_root=self._root).get_view(org_id)
        p = portfolio.portfolio
        tiles = [
            _tile("Repositories", str(p.get("repo_count", 0))),
            _tile("Health Score", str(p.get("health_score", 0.0))),
            _tile("Critical Findings", str(p.get("critical_count", 0)), accent="critical"),
            _tile("Stale Repos", str(p.get("stale_repos", 0)), accent="warning"),
        ]
        return {
            "schema": WALLBOARD_VERSION,
            "eng_id": self.ENG_ID,
            "scope": "organization",
            "org_id": org_id,
            "title": f"Organization — {org_id}",
            "tile_count": len(tiles),
            "tiles": tiles,
            "layout": "grid-2x2",
            "theme": "high-contrast",
            "portfolio_source": portfolio.source,
        }


_renderer: WallboardRenderer | None = None


def get_wallboard_renderer(project_root: Path | str) -> WallboardRenderer:
    global _renderer
    root = Path(project_root).resolve()
    if _renderer is None or _renderer._root != root:
        _renderer = WallboardRenderer(root)
    return _renderer


def reset_wallboard_renderer() -> None:
    global _renderer
    _renderer = None
