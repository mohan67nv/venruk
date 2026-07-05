"""ENG-0813 — Enterprise Analytics (Gen6, flag-gated: gen6_analytics).

Organization-wide analytics rollup: combines experience engagement with fleet
portfolio metrics into an executive analytics report. Consumes the analytics
core (ENG-0311 events) + PortfolioManager (ENG-0812) — no new platform capability.

Gated behind ``gen6_analytics`` (default OFF).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.experience.analytics import ExperienceAnalytics

_FLAG = "gen6_analytics"


class EnterpriseAnalytics:
    """ENG-0813 — org-wide analytics over engagement + portfolio."""

    ENG_ID = "ENG-0813"

    def __init__(
        self,
        project_root: Path | str,
        *,
        flags: FeatureFlagsRuntime | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._flags = flags or FeatureFlagsRuntime()
        self._experience = ExperienceAnalytics(self._root, flags=self._flags)

    def _guard(self) -> None:
        if not self._flags.is_enabled(_FLAG):
            raise PermissionError(f"Feature flag '{_FLAG}' is disabled — Enterprise Analytics unavailable")

    def organization_report(self, org_id: str, *, tenant_id: str | None = None) -> dict[str, Any]:
        self._guard()
        engagement = self._experience.engagement_report(tenant_id=tenant_id)
        portfolio = self._portfolio_metrics(org_id)
        return {
            "org_id": org_id,
            "engagement": engagement,
            "portfolio": portfolio,
            "eng_id": self.ENG_ID,
            "schema": "enterprise_analytics/1.0",
        }

    def _portfolio_metrics(self, org_id: str) -> dict[str, Any]:
        try:
            from venruk.enterprise.portfolio import PortfolioManager

            view = PortfolioManager(project_root=self._root).get_view(org_id)
            return {
                "repo_count": view.portfolio.get("repo_count", 0),
                "critical_count": view.portfolio.get("critical_count", 0),
                "health_score": view.portfolio.get("health_score", 0.0),
            }
        except Exception:
            return {"repo_count": 0, "critical_count": 0, "health_score": 0.0}

    @property
    def enabled(self) -> bool:
        return self._flags.is_enabled(_FLAG)
