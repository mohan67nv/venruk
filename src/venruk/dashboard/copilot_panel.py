"""Copilot dashboard panel — EngineeringWorkspace only (Wave C)."""
from __future__ import annotations

from typing import Any

from venruk.workspace.models import EngineeringWorkspace


def build_copilot_panel(workspace: EngineeringWorkspace) -> dict[str, Any]:
    """
    Production copilot panel widgets derived from workspace aggregates.

    Never calls Scanner or Copilot kernel directly for intelligence.
    """
    ctx = workspace.copilot_context
    review = workspace.review
    widgets: list[dict[str, Any]] = [
        {
            "type": "copilot_status",
            "title": "Copilot Context",
            "data": {
                "scan_id": ctx.scan_id,
                "citation_count": ctx.citation_count,
                "has_review": ctx.has_review,
                "review_id": ctx.review_id,
            },
        },
        {
            "type": "review_summary",
            "title": "Review Gate",
            "data": {
                "status": review.status.value if review else "unknown",
                "finding_count": len(workspace.findings),
                "recommendation_count": len(workspace.recommendations),
                "blocked": workspace.health.blocked_recommendations,
            },
        },
        {
            "type": "health_snapshot",
            "title": "Engineering Health",
            "data": workspace.health.to_dict(),
        },
    ]
    if workspace.learning:
        widgets.append(
            {
                "type": "learning_snapshot",
                "title": "Learning Outcomes",
                "data": workspace.learning.to_dict(),
            }
        )
    return {
        "panel": "copilot",
        "workspace_id": workspace.workspace_id,
        "repo_id": workspace.repo_id,
        "content_hash": workspace.content_hash,
        "widgets": widgets,
    }
