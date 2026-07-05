"""ENG-0311 — Experience Analytics (Gen6, flag-gated: gen6_analytics).

Measures product/experience engagement (views, searches, delight experiences)
via the privacy-respecting analytics core. No PII — actors are hashed.

Disabled unless the ``gen6_analytics`` feature flag is enabled. Callers get a
``PermissionError`` when the flag is off, so no Gen6 path runs in production
without explicit opt-in (Sprint 10+ acceptance criteria).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.platform.analytics_core import AnalyticsStore

_FLAG = "gen6_analytics"


class ExperienceAnalytics:
    """ENG-0311 — engagement analytics for the experience/product layer."""

    ENG_ID = "ENG-0311"

    def __init__(
        self,
        project_root: Path | str,
        *,
        flags: FeatureFlagsRuntime | None = None,
    ) -> None:
        self._store = AnalyticsStore(project_root, domain="experience")
        self._flags = flags or FeatureFlagsRuntime()

    def _guard(self) -> None:
        if not self._flags.is_enabled(_FLAG):
            raise PermissionError(f"Feature flag '{_FLAG}' is disabled — Experience Analytics unavailable")

    def record_engagement(
        self,
        kind: str,
        *,
        tenant_id: str = "default",
        actor: str | None = None,
        value: float = 1.0,
        tags: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        self._guard()
        event = self._store.record(kind, tenant_id=tenant_id, actor=actor, value=value, tags=tags)
        return event.to_dict()

    def engagement_report(self, *, tenant_id: str | None = None) -> dict[str, Any]:
        self._guard()
        report = self._store.aggregate(tenant_id=tenant_id)
        report["domain"] = "experience"
        report["eng_id"] = self.ENG_ID
        return report

    @property
    def enabled(self) -> bool:
        return self._flags.is_enabled(_FLAG)
