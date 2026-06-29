"""ScanReport v1 — the only public external contract for Face surfaces."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

SCAN_REPORT_SCHEMA_VERSION = "scan_report/1.0"

EXECUTIVE_MAX_DECISIONS = 3
DEVELOPER_ONLY_INTELLIGENCE_KEYS = frozenset({"auto_fix_prioritizer", "sprint_recommendations"})


class ReportProfile(str, Enum):
    DEVELOPER = "developer"
    SECURITY = "security"
    EXECUTIVE = "executive"
    COMPLIANCE = "compliance"
    MINIMAL = "minimal"
    SARIF = "sarif"


@dataclass(frozen=True)
class ScanReport:
    """Versioned public contract — external surfaces consume this only."""

    schema_version: str
    profile: ReportProfile
    snapshot_id: str
    scan_id: str
    repo_id: str
    tenant_id: str
    summary: dict[str, Any]
    findings_summary: dict[str, Any]
    intelligence: dict[str, Any]
    provenance: dict[str, Any]
    content_hash: str
    produced_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "profile": self.profile.value,
            "snapshot_id": self.snapshot_id,
            "scan_id": self.scan_id,
            "repo_id": self.repo_id,
            "tenant_id": self.tenant_id,
            "summary": self.summary,
            "findings_summary": self.findings_summary,
            "intelligence": self.intelligence,
            "provenance": self.provenance,
            "content_hash": self.content_hash,
            "produced_at": self.produced_at.isoformat(),
        }
