"""ENG-0719 — Operations Manager — SLO monitoring hooks (Sprint 6)."""
from __future__ import annotations

from typing import Any

from venruk.platform.slo_monitor import SLAMonitor


class OperationsManager:
    """SLO sampling and incident hook surface for the Engineering OS."""

    ENG_ID = "ENG-0719"

    def __init__(self, *, sla_monitor: SLAMonitor | None = None) -> None:
        self._sla = sla_monitor or SLAMonitor()

    def record_request(self, *, status_code: int) -> None:
        self._sla.record(status_code=status_code)

    def health_snapshot(self) -> dict[str, Any]:
        base = self._sla.platform_health()
        base["schema"] = "operations/1.0"
        return base

    def incident_hook(self, *, kind: str, detail: str) -> dict[str, Any]:
        return {
            "recorded": True,
            "kind": kind,
            "detail": detail[:500],
            "schema": "incident_hook/1.0",
        }
