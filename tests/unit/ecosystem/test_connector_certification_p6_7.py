"""P6-7 — connector certification pipeline (4 certified connectors)."""
from __future__ import annotations

import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from venruk.ecosystem.certification import ConnectorCertificationPipeline
from venruk.ecosystem.manifest import ConnectorManifest
from venruk.ecosystem.registry import MarketplaceRegistry, build_marketplace_report, default_connector_catalog
from venruk.ecosystem.signing import sign_manifest

EVIDENCE_PATH = Path("docs/architecture/03-integration/phase6/evidence/p6-7-marketplace-certification.json")


def test_four_connectors_certified_with_signed_manifests(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    pipeline = ConnectorCertificationPipeline()
    registry = MarketplaceRegistry(tmp_path)

    signed_manifests: list[ConnectorManifest] = []
    for manifest in default_connector_catalog():
        signed = sign_manifest(manifest, private_key)
        result = pipeline.certify(signed, public_key=public_key, smoke_ok=True)
        assert result.passed, result.failed_checks
        certified = ConnectorManifest(
            plugin_id=signed.plugin_id,
            name=signed.name,
            vendor=signed.vendor,
            version=signed.version,
            category=signed.category,
            capabilities=signed.capabilities,
            schema_version=signed.schema_version,
            signature=signed.signature,
            certified=True,
            certified_at=result.certified_at,
        )
        registry.register(certified)
        signed_manifests.append(certified)

    results = pipeline.certify_batch(tuple(signed_manifests), public_key=public_key)
    assert len(results) == 4
    assert all(r.passed for r in results)
    assert len(registry.list_connectors(certified_only=True)) == 4

    evidence = build_marketplace_report(certification_results=results)
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    assert evidence["status"] == "passed"
