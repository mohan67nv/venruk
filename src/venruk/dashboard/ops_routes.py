"""P6-10 — platform health, SLA status, and composition metrics routes."""
from __future__ import annotations

from pathlib import Path

from fastapi import Depends
from fastapi.responses import HTMLResponse

from venruk.dashboard.enterprise import require_scope
from venruk.platform.composition_metrics import get_composition_metrics
from venruk.platform.slo_monitor import get_sla_monitor
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope


_STATUS_PAGE_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Venruk Status</title></head>
<body>
  <h1>Venruk Platform Status</h1>
  <p>Enterprise SLA target: 99.9% API availability.</p>
  <p>See <code>GET /api/workspace/platform-health</code> for live SLO burn.</p>
  <p>Incident response: docs/operations/INCIDENT_RESPONSE_RUNBOOK.md</p>
</body>
</html>
"""


def register_ops_routes(app, *, project_root: Path) -> None:
    del project_root

    @app.get("/api/workspace/platform-health")
    def platform_health(
        identity: IdentityContext = Depends(require_scope(Scope.ORG_READ)),
    ) -> dict:
        del identity
        return {"status": "ok", "health": get_sla_monitor().platform_health()}

    @app.get("/api/composition/metrics")
    def composition_metrics(
        identity: IdentityContext = Depends(require_scope(Scope.ORG_READ)),
    ) -> dict:
        del identity
        return {"status": "ok", "metrics": get_composition_metrics().summary()}

    @app.get("/status", response_class=HTMLResponse)
    def status_page() -> str:
        return _STATUS_PAGE_HTML
