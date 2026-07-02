"""P6-16 — Marketplace v1.1 GA connectors."""
from __future__ import annotations

import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from venruk.ecosystem.manifest import ConnectorManifest
from venruk.ecosystem.marketplace_service import MarketplaceService
from venruk.ecosystem.marketplace_v11 import GA_CONNECTORS, build_marketplace_v11_report
from venruk.ecosystem.registry import MarketplaceRegistry
from venruk.ecosystem.signing import sign_manifest


def _seed(root: Path, plugin_id: str, name: str, category: str) -> None:
    private_key = Ed25519PrivateKey.generate()
    signed = sign_manifest(
        ConnectorManifest(
            plugin_id=plugin_id,
            name=name,
            vendor="venruk",
            version="1.1.0",
            category=category,
            capabilities=("integration",),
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


def test_marketplace_v11_slack_pagerduty_ga(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    for plugin_id, name, category in (
        ("slack", "Slack", "messaging"),
        ("pagerduty", "PagerDuty", "incident"),
        ("jira", "Jira", "workflow"),
    ):
        _seed(root, plugin_id, name, category)

    service = MarketplaceService(root)
    connectors = service.list_connectors()
    ga = {item["plugin_id"] for item in connectors if item.get("ga_status") == "ga"}
    assert GA_CONNECTORS.issubset(ga)
    slack = next(item for item in connectors if item["plugin_id"] == "slack")
    assert slack["marketplace_version"] == "1.1"
    assert slack["partner_tier"] == "partner"

    report = build_marketplace_v11_report(connectors=connectors)
    assert report["status"] == "passed"

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-16-marketplace-v11.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
