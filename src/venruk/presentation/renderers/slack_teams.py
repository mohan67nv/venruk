"""ENG-0415 — Slack/Teams Renderer (Gen7, flag-gated: gen7_slack_teams_renderer).

Publishes engineering insights to collaboration platforms using canonical View DTO
and ScanReport surfaces. Produces Slack Block Kit and Microsoft Teams Adaptive
Card payloads — no IDE-specific or reasoning logic.

Gated behind ``gen7_slack_teams_renderer`` (default OFF).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

SLACK_TEAMS_VERSION = "slack-teams-renderer/1.0"
_FLAG = "gen7_slack_teams_renderer"

Channel = Literal["slack", "teams"]


class SlackTeamsRendererError(Exception):
    """Raised on invalid view input or unsupported channel."""


def _kpi_fields(view: dict[str, Any]) -> list[dict[str, str]]:
    fields: list[dict[str, str]] = []
    for widget in view.get("widgets", []):
        wtype = str(widget.get("widget_type", widget.get("type", "")))
        if wtype not in {"kpi", "summary", "risk", "chart"}:
            continue
        title = str(widget.get("title") or widget.get("label") or widget.get("id", "Metric"))
        value = str(
            widget.get("value")
            or widget.get("score")
            or widget.get("count")
            or widget.get("total")
            or "—"
        )
        fields.append({"title": title, "value": value})
    return fields[:10]


def _summary_line(view: dict[str, Any]) -> str:
    kind = str(view.get("kind", "engineering"))
    title = str(view.get("title", kind.title()))
    widgets = view.get("widgets", [])
    return f"{title} — {len(widgets)} widget(s)"


class SlackTeamsRenderer:
    """ENG-0415 — collaboration-platform renderer."""

    ENG_ID = "ENG-0415"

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
                f"Feature flag '{_FLAG}' is disabled — Slack/Teams Renderer unavailable"
            )

    def render_slack_blocks(self, view: dict[str, Any]) -> dict[str, Any]:
        """Render a View DTO dict to Slack Block Kit payload."""
        self._guard()
        if not view:
            raise SlackTeamsRendererError("view payload is required")
        fields = _kpi_fields(view)
        blocks: list[dict[str, Any]] = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": _summary_line(view), "emoji": True},
            }
        ]
        if fields:
            slack_fields = [
                {"type": "mrkdwn", "text": f"*{f['title']}*\n{f['value']}"} for f in fields
            ]
            # Slack sections support max 10 fields; chunk by 10
            for i in range(0, len(slack_fields), 10):
                blocks.append({"type": "section", "fields": slack_fields[i : i + 10]})
        blocks.append(
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"_Venruk {SLACK_TEAMS_VERSION} · {self.ENG_ID}_",
                    }
                ],
            }
        )
        return {
            "schema": SLACK_TEAMS_VERSION,
            "channel": "slack",
            "eng_id": self.ENG_ID,
            "blocks": blocks,
            "block_count": len(blocks),
        }

    def render_teams_card(self, view: dict[str, Any]) -> dict[str, Any]:
        """Render a View DTO dict to Microsoft Teams Adaptive Card payload."""
        self._guard()
        if not view:
            raise SlackTeamsRendererError("view payload is required")
        fields = _kpi_fields(view)
        body: list[dict[str, Any]] = [
            {"type": "TextBlock", "text": _summary_line(view), "weight": "Bolder", "size": "Medium"}
        ]
        for field in fields:
            body.append(
                {
                    "type": "ColumnSet",
                    "columns": [
                        {
                            "type": "Column",
                            "width": "stretch",
                            "items": [{"type": "TextBlock", "text": field["title"], "isSubtle": True}],
                        },
                        {
                            "type": "Column",
                            "width": "auto",
                            "items": [
                                {"type": "TextBlock", "text": field["value"], "weight": "Bolder"}
                            ],
                        },
                    ],
                }
            )
        return {
            "schema": SLACK_TEAMS_VERSION,
            "channel": "teams",
            "eng_id": self.ENG_ID,
            "type": "AdaptiveCard",
            "version": "1.4",
            "body": body,
        }

    def render(self, view: dict[str, Any], *, channel: Channel = "slack") -> dict[str, Any]:
        if channel == "slack":
            return self.render_slack_blocks(view)
        if channel == "teams":
            return self.render_teams_card(view)
        raise SlackTeamsRendererError(f"unsupported channel: {channel}")

    def render_from_project(
        self,
        kind: str = "engineering",
        *,
        channel: Channel = "slack",
        persona: str = "repo",
    ) -> dict[str, Any]:
        """Build view via FaceService and render for the target channel."""
        self._guard()
        from venruk.app.face_service import FaceService

        bundle = FaceService().build(self._root, persist=False, persona=persona)
        view = FaceService().render_persona(bundle.workspace, persona, intelligence=bundle.intelligence)
        payload = self.render(view, channel=channel)
        payload["view_kind"] = kind
        payload["content_hash"] = bundle.workspace.content_hash
        return payload


_renderer: SlackTeamsRenderer | None = None


def get_slack_teams_renderer(project_root: Path | str = ".") -> SlackTeamsRenderer:
    global _renderer
    root = Path(project_root).resolve()
    if _renderer is None or _renderer._root != root:
        _renderer = SlackTeamsRenderer(root)
    return _renderer


def reset_slack_teams_renderer() -> None:
    global _renderer
    _renderer = None
