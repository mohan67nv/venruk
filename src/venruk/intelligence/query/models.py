"""
Query result DTOs for the RepositoryQueryEngine.

All DTOs are immutable frozen dataclasses.  They carry pre-computed,
consumer-ready fields — no persistence structures, no raw dicts, no JSON.

Design contract
---------------
- Every DTO is frozen (read-only after construction).
- No DTO holds a reference to a mutable ScanResult or KnowledgeGraph.
- Numeric risk scores use a 0.0–10.0 CVSS-aligned scale.
- ``None`` in optional fields means "data not available" — never "zero".
- DTOs are created by RepositoryQueryEngine; consumers never construct them.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from venruk.core.models import (
        ConfidenceLevel,
        Finding,
        FindingCategory,
        Grade,
        ScoreCard,
        Severity,
    )
    from venruk.intelligence.reachability_models import ReachabilityStatus
    from venruk.store._models import ScanManifest


# ─── Finding ──────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class FindingResult:
    """
    Lightweight read-only view of a repository finding.

    This is the primary query result type.  It wraps the canonical Finding
    and adds query-time enrichments (risk_score, reachability_status).

    Finding objects are from the scan model and are themselves immutable
    enough to be held by reference — the engine never copies them.
    """

    finding: "Finding"
    """The underlying Finding.  Read-only; treat as opaque."""

    risk_score: float
    """
    Computed risk score 0.0–10.0 (CVSS-aligned scale).
    Derived from severity + reachability at index time.
    """

    reachability_status: "ReachabilityStatus | None" = None
    """
    REACHABLE / UNREACHABLE / UNKNOWN from the attack-path analysis.
    None for findings that were not analyzed (pre-GA-1 scans).
    """

    attack_path_count: int = 0
    """Number of distinct attack paths that lead to this finding."""

    # ── Convenience accessors (delegates to finding) ─────────────────────────

    @property
    def id(self) -> str:
        return self.finding.id

    @property
    def title(self) -> str:
        return self.finding.title

    @property
    def severity(self) -> "Severity":
        return self.finding.severity

    @property
    def category(self) -> "FindingCategory":
        return self.finding.category

    @property
    def rule_id(self) -> str:
        return self.finding.rule_id

    @property
    def file_path(self) -> str:
        return self.finding.location.file_path

    @property
    def owner(self) -> "str | None":
        return self.finding.owner

    @property
    def tags(self) -> list[str]:
        return list(self.finding.tags)

    @property
    def is_reachable(self) -> bool:
        from venruk.intelligence.reachability_models import ReachabilityStatus
        return self.reachability_status == ReachabilityStatus.REACHABLE

    @property
    def is_root_cause(self) -> bool:
        return self.finding.is_root_cause


# ─── Reachability ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ReachabilityResult:
    """
    Reachability summary for a single finding.

    Produced by engine.reachability(finding_id).
    """

    finding_id: str
    status: "ReachabilityStatus"
    attack_path_count: int
    entrypoint_ids: list[str] = field(default_factory=list)
    hard_gaps: int = 0
    soft_gaps: int = 0
    depth_limit_hit: bool = False
    analysis_version: str = ""

    @property
    def is_reachable(self) -> bool:
        from venruk.intelligence.reachability_models import ReachabilityStatus
        return self.status == ReachabilityStatus.REACHABLE


# ─── Risk ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RiskResult:
    """
    Computed risk record for a single finding.

    ``risk_score`` is the canonical risk metric.  It is computed once at
    engine index time and never recomputed per query.

    Risk score formula (0.0–10.0):
      base score = severity_weight * confidence_weight
      reachability multiplier: REACHABLE → 1.0, UNKNOWN → 0.8, UNREACHABLE → 0.3
      cvss override: when cvss_score is available it is used as the base directly.
    """

    finding_id: str
    title: str
    severity: "Severity"
    risk_score: float
    """Canonical risk score 0.0–10.0."""

    cvss_score: float | None = None
    """CVSS base score when available."""

    reachability_status: "ReachabilityStatus | None" = None
    file_path: str = ""
    owner: str | None = None
    is_root_cause: bool = False


@dataclass(frozen=True)
class RiskDistribution:
    """Aggregate risk breakdown across all findings."""

    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0
    reachable_count: int = 0
    unreachable_count: int = 0
    unknown_count: int = 0
    mean_risk_score: float = 0.0
    max_risk_score: float = 0.0

    @property
    def total(self) -> int:
        return self.critical + self.high + self.medium + self.low + self.info


@dataclass(frozen=True)
class RiskSummary:
    """
    Rolled-up risk posture for the repository.

    Produced by engine.risk_summary().
    """

    total_findings: int
    reachable_findings: int
    critical_reachable: int
    high_reachable: int
    mean_risk_score: float
    max_risk_score: float
    analysis_complete: bool
    distribution: RiskDistribution


# ─── Scan ─────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ScanSummary:
    """
    High-level scan summary returned by engine.summary().

    Combines ScoreCard, manifest metadata, and aggregate finding counts
    into a single consumer-ready object.
    """

    scan_id: str
    grade: str
    overall_score: float
    security_score: float
    total_findings: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    reachable_count: int
    files_scanned: int
    lines_scanned: int
    duration_seconds: float
    scan_completed_at: datetime | None
    git_branch: str | None
    git_commit: str | None
    analysis_complete: bool
    store_backend: str
