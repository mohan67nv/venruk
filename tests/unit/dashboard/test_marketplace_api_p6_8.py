"""P6-8 — marketplace dashboard API."""
from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from venruk.ecosystem.manifest import ConnectorManifest
from venruk.ecosystem.marketplace_service import MarketplaceService
from venruk.ecosystem.registry import MarketplaceRegistry
from venruk.ecosystem.signing import sign_manifest


def _seed_certified_connector(root, plugin_id: str, name: str, category: str) -> None:
    private_key = Ed25519PrivateKey.generate()
    manifest = sign_manifest(
        ConnectorManifest(
            plugin_id=plugin_id,
            name=name,
            vendor="venruk",
            version="1.0.0",
            category=category,
            capabilities=("integration",),
        ),
        private_key,
    )
    certified = ConnectorManifest(
        plugin_id=manifest.plugin_id,
        name=manifest.name,
        vendor=manifest.vendor,
        version=manifest.version,
        category=manifest.category,
        capabilities=manifest.capabilities,
        signature=manifest.signature,
        certified=True,
        certified_at="2026-07-01T00:00:00+00:00",
    )
    MarketplaceRegistry(root).register(certified)


def test_marketplace_api_lists_and_enables_connectors(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    root = tmp_path / "repo"
    root.mkdir()
    _seed_certified_connector(root, "slack", "Slack", "messaging")

    from fastapi.testclient import TestClient
    from venruk.dashboard.server import app

    client = TestClient(app)
    headers = {"X-Venruk-Subject": "admin", "X-Venruk-Roles": "admin"}

    listed = client.get(
        "/api/marketplace/connectors",
        params={"project_root_param": str(root)},
        headers=headers,
    )
    assert listed.status_code == 200
    connectors = listed.json()["connectors"]
    assert any(item["plugin_id"] == "slack" for item in connectors)

    enabled = client.post(
        "/api/marketplace/connectors/slack/enable",
        params={"project_root_param": str(root)},
        headers=headers,
    )
    assert enabled.status_code == 200
    assert enabled.json()["connector"]["enabled"] is True

    service = MarketplaceService(root)
    slack = next(item for item in service.list_connectors() if item["plugin_id"] == "slack")
    assert slack["enabled"] is True
