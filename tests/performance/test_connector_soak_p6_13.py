"""P6-13 — connector enable/disable performance soak."""
from __future__ import annotations

import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from tests.performance.test_slo_gates_green import percentile
from venruk.ecosystem.connector_soak import ConnectorSoakMonitor
from venruk.ecosystem.manifest import ConnectorManifest
from venruk.ecosystem.marketplace_service import MarketplaceService
from venruk.ecosystem.registry import MarketplaceRegistry
from venruk.ecosystem.signing import sign_manifest


def _seed(root: Path, plugin_id: str) -> None:
    private_key = Ed25519PrivateKey.generate()
    signed = sign_manifest(
        ConnectorManifest(
            plugin_id=plugin_id,
            name=plugin_id.title(),
            vendor="venruk",
            version="1.0.0",
            category="integration",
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


def test_connector_soak_latency_under_budget(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    for plugin_id in ("slack", "jira", "pagerduty", "backstage"):
        _seed(root, plugin_id)

    service = MarketplaceService(root)
    monitor = ConnectorSoakMonitor()
    latencies: list[float] = []
    for _ in range(10):
        samples = monitor.run_cycle(service, ("slack", "jira", "pagerduty", "backstage"))
        latencies.extend(sample.latency_ms for sample in samples)

    p95 = percentile(latencies, 95)
    assert p95 <= 500.0, f"connector soak p95={p95:.1f}ms exceeds 500ms budget"

    evidence = {
        "sprint": "P6-13",
        "samples": len(latencies),
        "p95_ms": round(p95, 2),
        "budget_ms": 500.0,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-13-connector-soak-performance.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
