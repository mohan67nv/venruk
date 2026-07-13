"""P6-13 — full-stack Phase 6 procurement scenarios."""
from __future__ import annotations

import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from venruk.ecosystem.manifest import ConnectorManifest
from venruk.ecosystem.marketplace_service import MarketplaceService
from venruk.ecosystem.registry import MarketplaceRegistry
from venruk.ecosystem.signing import sign_manifest
from venruk.platform.procurement_demo import verify_procurement_demo_readiness


def _seed(root: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    signed = sign_manifest(
        ConnectorManifest(
            plugin_id="slack",
            name="Slack",
            vendor="venruk",
            version="1.0.0",
            category="messaging",
            capabilities=("outcome.notify",),
        ),
        private_key,
    )
    MarketplaceRegistry(root).register(
        ConnectorManifest(
            plugin_id=signed.plugin_id,
            name=signed.name,
            vendor=signed.vendor,
            version=signed.version,
            category=signed.category,
            capabilities=signed.capabilities,
            signature=signed.signature,
            certified=True,
            certified_at="2026-07-01T00:00:00+00:00",
        )
    )


def test_p6_13_procurement_demo_and_marketplace_revocation_flow(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    root = tmp_path / "repo"
    root.mkdir()
    _seed(root)

    readiness = verify_procurement_demo_readiness(project_root=root)
    assert readiness["status"] == "ok"
    assert readiness["checks"]["business_scenarios"] is True
    assert readiness["checks"]["enterprise_scenarios"] is True

    service = MarketplaceService(root)
    service.enable_connector("slack")
    service.revoke_connector("slack", reason="compromised_plugin")

    from fastapi.testclient import TestClient
    from venruk.dashboard.server import app
    from venruk.dashboard.v1_routes import register_v1_routes
    from fastapi import FastAPI

    bff = FastAPI()
    register_v1_routes(bff, project_root=root)
    client = TestClient(bff, raise_server_exceptions=False)

    business_modes = client.get(
        "/v1/api/workspace/modes",
        headers={"X-Venruk-Tier": "business"},
    )
    assert business_modes.status_code == 200

    enterprise_memory = client.get(
        "/v1/api/memory/recall",
        params={"fingerprint": "demo-fp", "category": "security.sast"},
        headers={"X-Venruk-Tier": "enterprise"},
    )
    assert enterprise_memory.status_code == 200

    dashboard = TestClient(app)
    headers = {"X-Venruk-Subject": "admin", "X-Venruk-Roles": "admin"}
    connectors = dashboard.get(
        "/api/marketplace/connectors",
        params={"project_root_param": str(root)},
        headers=headers,
    )
    assert connectors.status_code == 200
    slack = next(item for item in connectors.json()["connectors"] if item["plugin_id"] == "slack")
    assert slack["revoked"] is True

    evidence = {
        "sprint": "P6-13",
        "procurement_demo_ready": True,
        "business_modes_ok": True,
        "enterprise_memory_ok": True,
        "marketplace_revocation_ok": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-13-scenarios.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
