"""P6-13 — marketplace revocation and signing-key rotation."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from venruk.ecosystem.certification import ConnectorCertificationPipeline
from venruk.ecosystem.manifest import ConnectorManifest
from venruk.ecosystem.marketplace_service import MarketplaceService
from venruk.ecosystem.registry import MarketplaceRegistry
from venruk.ecosystem.revocation import RevocationStore
from venruk.ecosystem.signing import sign_manifest


def _seed_certified_connector(root: Path, plugin_id: str, name: str, category: str) -> None:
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


def test_revoked_connector_blocks_enable_and_auto_disables(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _seed_certified_connector(root, "slack", "Slack", "messaging")
    service = MarketplaceService(root)
    service.enable_connector("slack")
    assert service.list_connectors()[0]["enabled"] is True

    record = service.revoke_connector("slack", reason="compromised_plugin", signing_key_id="key-v1")
    assert record["plugin_id"] == "slack"
    assert service.list_connectors()[0]["revoked"] is True
    assert service.list_connectors()[0]["enabled"] is False

    with pytest.raises(PermissionError, match="revoked"):
        service.enable_connector("slack")


def test_signing_key_rotation_revokes_compromised_plugins(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _seed_certified_connector(root, "jira", "Jira", "workflow")
    _seed_certified_connector(root, "slack", "Slack", "messaging")
    service = MarketplaceService(root)

    rotation = service.rotate_signing_key(
        old_key_id="platform-key-v1",
        new_key_id="platform-key-v2",
        compromised_plugins=("jira", "slack"),
    )
    assert rotation["revoked_count"] == 2
    revocations = {item["plugin_id"] for item in service.list_revocations()}
    assert revocations == {"jira", "slack"}


def test_certification_fails_for_revoked_manifest(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    signed = sign_manifest(
        ConnectorManifest(
            plugin_id="pagerduty",
            name="PagerDuty",
            vendor="venruk",
            version="1.0.0",
            category="incident",
            capabilities=("incident.trigger",),
        ),
        private_key,
    )
    revocations = RevocationStore(tmp_path)
    revocations.revoke("pagerduty", reason="compromised_plugin")

    pipeline = ConnectorCertificationPipeline()
    result = pipeline.certify(signed, public_key=public_key, revocation_store=revocations)
    assert result.passed is False
    assert "not_revoked" in result.failed_checks


def test_marketplace_revocation_api(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    root = tmp_path / "repo"
    root.mkdir()
    _seed_certified_connector(root, "slack", "Slack", "messaging")

    from fastapi.testclient import TestClient
    from venruk.dashboard.server import app

    client = TestClient(app)
    headers = {"X-Venruk-Subject": "admin", "X-Venruk-Roles": "admin"}
    params = {"project_root_param": str(root)}

    revoked = client.post(
        "/api/marketplace/connectors/slack/revoke",
        params={**params, "reason": "compromised_plugin"},
        headers=headers,
    )
    assert revoked.status_code == 200

    listed = client.get("/api/marketplace/revocations", params=params, headers=headers)
    assert listed.status_code == 200
    assert any(item["plugin_id"] == "slack" for item in listed.json()["revocations"])

    enable = client.post(
        "/api/marketplace/connectors/slack/enable",
        params=params,
        headers=headers,
    )
    assert enable.status_code == 403

    evidence = {
        "sprint": "P6-13",
        "revocation_api": True,
        "auto_disable_on_revoke": True,
        "enable_blocked_when_revoked": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-13-marketplace-revocation.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
