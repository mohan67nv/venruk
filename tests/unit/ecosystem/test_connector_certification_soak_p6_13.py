"""P6-13 — certified connector certification soak evidence."""
from __future__ import annotations

import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from venruk.ecosystem.certification import ConnectorCertificationPipeline
from venruk.ecosystem.connector_soak import ConnectorSoakMonitor
from venruk.ecosystem.manifest import ConnectorManifest
from venruk.ecosystem.marketplace_service import MarketplaceService
from venruk.ecosystem.registry import MarketplaceRegistry, default_connector_catalog
from venruk.ecosystem.signing import sign_manifest


def test_certified_connector_soak_pilot_report(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    pipeline = ConnectorCertificationPipeline()
    registry = MarketplaceRegistry(root)
    plugin_ids: list[str] = []

    for manifest in default_connector_catalog():
        signed = sign_manifest(manifest, private_key)
        result = pipeline.certify(signed, public_key=public_key)
        assert result.passed
        certified = ConnectorManifest(
            plugin_id=signed.plugin_id,
            name=signed.name,
            vendor=signed.vendor,
            version=signed.version,
            category=signed.category,
            capabilities=signed.capabilities,
            signature=signed.signature,
            certified=True,
            certified_at=result.certified_at,
        )
        registry.register(certified)
        plugin_ids.append(certified.plugin_id)

    service = MarketplaceService(root)
    monitor = ConnectorSoakMonitor()
    all_samples = []
    for _ in range(3):
        all_samples.extend(monitor.run_cycle(service, tuple(plugin_ids)))

    report = monitor.build_pilot_report(samples=tuple(all_samples), cycles=3)
    assert report["status"] == "passed"
    assert report["pilot_days"] == ConnectorSoakMonitor.PILOT_DAYS
    assert report["samples"] == len(plugin_ids) * 3

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-13-connector-soak.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
