"""ENG-0417 — Mobile Renderer (Gen8, flag-gated: gen8_mobile_renderer).

Provides native mobile engineering experiences from canonical View DTO surfaces.
Produces compact single-column card layouts optimized for iOS, Android, and PWA
clients — no parallel intelligence or reasoning path.

Gated behind ``gen8_mobile_renderer`` (default OFF).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

MOBILE_RENDERER_VERSION = "mobile-renderer/1.0"
_FLAG = "gen8_mobile_renderer"
_MAX_CARDS = 6

MobilePlatform = Literal["ios", "android", "pwa"]


class MobileRendererError(Exception):
    """Raised on invalid view input or unsupported platform."""


def _card_from_widget(widget: dict[str, Any]) -> dict[str, Any] | None:
    wtype = str(widget.get("widget_type", widget.get("type", "")))
    if wtype not in {"kpi", "summary", "risk", "chart", "trend", "recommendation"}:
        return None
    title = str(widget.get("title") or widget.get("label") or widget.get("id", "Metric"))
    value = str(
        widget.get("value")
        or widget.get("score")
        or widget.get("count")
        or widget.get("total")
        or "—"
    )
    subtitle = str(widget.get("subtitle") or widget.get("description") or "")
    accent = "critical" if wtype == "risk" else "primary"
    return {
        "card_id": str(widget.get("id") or widget.get("widget_id", title)),
        "title": title,
        "value": value,
        "subtitle": subtitle,
        "widget_type": wtype,
        "accent": accent,
        "tap_action": f"venruk://widget/{widget.get('id', title)}",
    }


def _cards_from_view(view: dict[str, Any]) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    for widget in view.get("widgets", []):
        card = _card_from_widget(widget)
        if card is not None:
            cards.append(card)
        if len(cards) >= _MAX_CARDS:
            break
    return cards


def _platform_envelope(platform: MobilePlatform, payload: dict[str, Any]) -> dict[str, Any]:
    base: dict[str, Any] = {
        "schema": MOBILE_RENDERER_VERSION,
        "platform": platform,
        "eng_id": "ENG-0417",
        **payload,
    }
    if platform == "ios":
        base["ui_kit"] = "swiftui-cards"
    elif platform == "android":
        base["ui_kit"] = "compose-cards"
    else:
        base["ui_kit"] = "pwa-stack"
    return base


class MobileRenderer:
    """ENG-0417 — mobile presentation renderer."""

    ENG_ID = "ENG-0417"

    def __init__(
        self,
        project_root: Path | str = ".",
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
                f"Feature flag '{_FLAG}' is disabled — Mobile Renderer unavailable"
            )

    def supported_platforms(self) -> list[str]:
        return ["ios", "android", "pwa"]

    def render_view(
        self,
        view: dict[str, Any],
        *,
        platform: MobilePlatform = "pwa",
    ) -> dict[str, Any]:
        """Render a View DTO dict as a mobile screen payload."""
        self._guard()
        if not view:
            raise MobileRendererError("view payload is required")
        if platform not in self.supported_platforms():
            raise MobileRendererError(f"unsupported platform: {platform}")
        cards = _cards_from_view(view)
        return _platform_envelope(
            platform,
            {
                "screen_id": str(view.get("kind", "engineering")),
                "title": str(view.get("title", view.get("kind", "Engineering"))),
                "layout": "single-column",
                "card_count": len(cards),
                "cards": cards,
                "navigation": {
                    "back_enabled": True,
                    "deep_link": f"venruk://view/{view.get('kind', 'engineering')}",
                },
            },
        )

    def render_summary(
        self,
        *,
        platform: MobilePlatform = "pwa",
        persona: str = "repo",
    ) -> dict[str, Any]:
        """Executive mobile summary — top KPIs only."""
        self._guard()
        from venruk.app.face_service import FaceService

        bundle = FaceService().build(self._root, persist=False, persona=persona)
        view = FaceService().render_persona(bundle.workspace, persona, intelligence=bundle.intelligence)
        payload = self.render_view(view, platform=platform)
        payload["mode"] = "summary"
        payload["content_hash"] = bundle.workspace.content_hash
        return payload

    def render_from_project(
        self,
        kind: str = "engineering",
        *,
        platform: MobilePlatform = "pwa",
        persona: str = "repo",
    ) -> dict[str, Any]:
        """Build view via FaceService and render for the target mobile platform."""
        self._guard()
        from venruk.app.face_service import FaceService

        bundle = FaceService().build(self._root, persist=False, persona=persona)
        view = FaceService().render_view(bundle.workspace, kind, intelligence=bundle.intelligence)
        payload = self.render_view(view, platform=platform)
        payload["view_kind"] = kind
        payload["content_hash"] = bundle.workspace.content_hash
        return payload


_renderer: MobileRenderer | None = None


def get_mobile_renderer(project_root: Path | str = ".") -> MobileRenderer:
    global _renderer
    root = Path(project_root).resolve()
    if _renderer is None or _renderer._root != root:
        _renderer = MobileRenderer(root)
    return _renderer


def reset_mobile_renderer() -> None:
    global _renderer
    _renderer = None
