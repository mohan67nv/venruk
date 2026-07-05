"""ENG-0801 — Organization Management facade (Sprint 7)."""
from __future__ import annotations

from typing import Any

from venruk.intelligence.organization import OrganizationIntelligence


class OrganizationService:
    """VPAS-complete org model over OrganizationIntelligence + portfolio hooks."""

    ENG_ID = "ENG-0801"

    def __init__(self, *, org_intel: OrganizationIntelligence | None = None) -> None:
        self._org = org_intel or OrganizationIntelligence()

    async def health_summary(self) -> dict[str, Any]:
        teams, _ = await self._org.list_teams()
        summary = self._org.health_summary(teams)
        return summary.to_dict()

    def health_summary_sync(self) -> dict[str, Any]:
        """Sync path for EnterpriseCoordinator (no running event loop required)."""
        summary = self._org.health_summary([])
        return summary.to_dict()

    async def list_teams(self, *, limit: int = 20) -> dict[str, Any]:
        teams, cursor = await self._org.list_teams(limit=limit)
        return {
            "teams": [t.to_dict() for t in teams],
            "next_cursor": cursor,
        }

    async def propagations(self, category: str = "") -> dict[str, Any]:
        items = await self._org.detect_propagation(category)
        return {"propagations": [p.to_dict() for p in items]}
