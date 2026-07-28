"""Engineering OS /v1/api/os/* routes."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, Request

from venruk.dashboard.routes.common import _parse_tenant_config


def register_os_routes(app: FastAPI, root: Path, os_coordinator: Any) -> None:
    _os = os_coordinator

    @app.get("/v1/api/os/health")
    def get_os_health(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        payload = _os.health()
        payload["status"] = "ok"
        return payload

    @app.get("/v1/api/os/feature-flags")
    def get_os_feature_flags(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        return {"status": "ok", "tenant_id": tenant.tenant_id, **_os.feature_flags()}

    @app.post("/v1/api/os/commands")
    async def post_os_command(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        body = await request.json()
        result = _os.dispatch(
            str(body.get("command", "")),
            payload=body.get("payload"),
            actor=str(body.get("actor", "anonymous")),
            tenant_id=tenant.tenant_id,
        )
        return {"status": "ok", "command_result": result.to_dict()}

    @app.post("/v1/api/os/capabilities/{eng_id}/invoke")
    async def post_os_capability_invoke(
        eng_id: str,
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        body = await request.json()
        result = _os.invoke_capability(
            eng_id,
            tenant_id=tenant.tenant_id,
            actor=str(body.get("actor", "anonymous")),
            **{k: v for k, v in body.items() if k not in {"actor"}},
        )
        return {"status": "ok", "capability_result": result.to_dict()}
