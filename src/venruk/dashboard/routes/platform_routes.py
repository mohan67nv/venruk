"""P-06 Wave 4 — platform ops BFF (M012 / H-17 / H-18)."""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Header

from venruk.app.job_orchestrator import get_job_orchestrator
from venruk.dashboard.routes.common import _parse_tenant_config, _require_domain
from venruk.platform.queue_backend import MAX_JOB_ATTEMPTS, resolve_worker_mode
from venruk.platform.slo_monitor import get_sla_monitor


def register_platform_routes(app: FastAPI) -> None:
    @app.get("/v1/api/platform/ops/health")
    def platform_ops_health(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        health = get_sla_monitor().platform_health()
        orchestrator = get_job_orchestrator()
        worker = orchestrator.worker_status()
        return {
            "status": "ok",
            "health": health,
            "worker": worker,
            "max_job_attempts": MAX_JOB_ATTEMPTS,
        }

    @app.get("/v1/api/platform/worker/status")
    def platform_worker_status(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        orchestrator = get_job_orchestrator()
        return {
            "status": "ok",
            "worker_mode": resolve_worker_mode(),
            **orchestrator.worker_status(),
        }

    @app.get("/v1/api/platform/worker/dlq")
    def platform_worker_dlq(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        orchestrator = get_job_orchestrator()
        entries = orchestrator.dead_letters()
        return {
            "status": "ok",
            "dead_letters": entries,
            "count": len(entries),
        }
