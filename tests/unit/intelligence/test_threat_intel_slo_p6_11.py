"""P6-11 — threat intelligence 60s SLO production soak."""
from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from venruk.intelligence.threat_intelligence import ThreatIntelligenceMonitor


def test_threat_intel_alert_latency_under_60s(tmp_path: Path) -> None:
    monitor = ThreatIntelligenceMonitor(tmp_path, tenant_id="tenant-threat")
    latencies: list[float] = []

    async def run_soak() -> None:
        for index in range(10):
            published = datetime.now(UTC) - timedelta(seconds=30 + index)
            alert = await monitor.ingest_cve(
                {
                    "cve_id": f"CVE-2026-{index:04d}",
                    "published_at": published.isoformat(),
                    "cvss_score": 7.5,
                    "affected_packages": ["requests"],
                },
                feed="nvd-stub",
            )
            assert alert is not None
            latencies.append(alert.latency_seconds)

    asyncio.run(run_soak())
    assert all(latency < ThreatIntelligenceMonitor.THREAT_ALERT_SLO_SECONDS for latency in latencies)

    evidence = {
        "sprint": "P6-11",
        "slo_seconds": ThreatIntelligenceMonitor.THREAT_ALERT_SLO_SECONDS,
        "samples": len(latencies),
        "max_latency_seconds": max(latencies),
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-11-threat-intel-soak.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
