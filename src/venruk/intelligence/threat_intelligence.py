"""
Threat Intelligence — Team+ tier, 60-second SLO.

Subscribes to NVD, GitHub Advisory, OSV feeds.
SLO: CVE published → workspace alert < 60 seconds. Measured and logged.
Cross-references dependency graph in current snapshot.
Broadcasts CVEAlert via SSE on match.

Today: stub that defines the contract.
Gen5 upgrade: wire real NVD/OSV feed polling + dependency graph cross-reference.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class CVEAlert:
    cve_id: str
    published_at: str
    alert_delivered_at: str
    latency_seconds: float
    cvss_score: float
    affected_packages: list[str]
    affected_findings: list[str]
    reachable_findings: list[str]
    mitigation: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "cve_id": self.cve_id,
            "published_at": self.published_at,
            "alert_delivered_at": self.alert_delivered_at,
            "latency_seconds": self.latency_seconds,
            "cvss_score": self.cvss_score,
            "affected_packages": self.affected_packages,
            "affected_findings": self.affected_findings,
            "reachable_findings": self.reachable_findings,
            "mitigation": self.mitigation,
        }


class ThreatIntelligenceMonitor:
    """
    Threat intelligence monitor stub.

    Gen5 upgrade: implement NVD, GitHub Advisory, OSV feed subscription
    with < 60s SLO from CVE publication to workspace SSE broadcast.
    """

    async def start_monitoring(self) -> None:
        pass  # Gen5: start background polling loop for CVE feeds

    async def ingest_cve(self, cve_data: dict[str, Any], feed: str) -> CVEAlert | None:
        return None  # Gen5: cross-reference dependency graph + emit SSE
