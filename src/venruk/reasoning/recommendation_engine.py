"""ENG-0209 — Recommendation Engine (Sprint 3)."""
from __future__ import annotations

from typing import Any

from venruk.intelligence.services.serialization import recommendation_action_item
from venruk.reasoning.decision_intelligence import DecisionIntelligenceEngineV2


class RecommendationEngine:
    """Normalize workspace recommendations and optionally ROI-rank them."""

    def __init__(self) -> None:
        self._roi = DecisionIntelligenceEngineV2()

    def list_action_items(
        self,
        workspace: Any,
        *,
        scan_id: str = "",
        limit: int = 12,
    ) -> list[dict[str, Any]]:
        repo = getattr(workspace, "repository_summary", None)
        sid = scan_id or str(getattr(repo, "scan_id", "") or "")
        return [
            recommendation_action_item(rec, scan_id=sid)
            for rec in getattr(workspace, "recommendations", [])[:limit]
        ]

    def rank_recommendations(
        self,
        workspace: Any,
        *,
        limit: int = 12,
    ) -> list[dict[str, Any]]:
        items = self.list_action_items(workspace, limit=limit)
        scored = self._roi.rank_with_roi(items)
        return [s.to_dict() for s in scored]
