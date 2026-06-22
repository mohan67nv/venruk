"""
Risk Attribution Models — Phase D2.

Introduces graph-backed, reachability-aware risk attribution models that
extend the legacy ``RiskAttributionEngine.calculate_risk()`` output without
changing it.

Models
------
  ``RiskRecord``           — per-finding risk record with reachability context.
  ``OwnerRiskSummary``     — aggregated risk for a single owner (TEAM or OWNER
                             node), including reachability breakdown.
  ``RiskAttributionReport``— full report produced by
                             ``RiskAttributionEngine.calculate_risk_report()``.

Backward compatibility
----------------------
``RiskAttributionReport.to_legacy_dict()`` returns the exact same structure
as the pre-D2 ``calculate_risk()`` output so that
``ScanResult.metadata["risk_attribution"]`` consumers need no changes.

Reachability values (``reachability_status``)
---------------------------------------------
  ``"reachable"``       — ``ReachabilityStatus.REACHABLE``
  ``"unreachable"``     — ``ReachabilityStatus.UNREACHABLE``
  ``"unknown"``         — ``ReachabilityStatus.UNKNOWN``
  ``"not_analyzed"``    — No ``ReachabilityReport`` was supplied or the
                          finding was not present in the report.

Query helpers (module-level functions)
--------------------------------------
  ``risk_for_owner(report, owner)``
      Return the ``OwnerRiskSummary`` for an owner name, or ``None``.

  ``findings_by_risk(report, min_score, reachability_filter)``
      Return ``RiskRecord`` list sorted by severity weight descending,
      with optional floor score and reachability status filter.

  ``attack_paths_by_risk(attack_paths)``
      Sort attack paths by reachability confidence (HIGH → MEDIUM → LOW).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from codecto.intelligence.analysis_provenance import AnalysisEvidence
    from codecto.intelligence.reachability_models import AttackPath


# ── Constants ─────────────────────────────────────────────────────────────────

ANALYSIS_VERSION = "risk_attribution.v2"

# Reachability status sentinel used when no report was available.
NOT_ANALYZED = "not_analyzed"

# Confidence ordering for sorting (highest first).
_CONFIDENCE_ORDER: dict[str, int] = {"HIGH": 0, "MEDIUM": 1, "LOW": 2, "N/A": 3}


# ── RiskRecord ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RiskRecord:
    """
    Per-finding risk record enriched with reachability and ownership context.

    Every finding processed by ``RiskAttributionEngine.calculate_risk_report()``
    produces exactly one ``RiskRecord``.

    Immutable (frozen dataclass) to guarantee that sorted collections and
    caches remain consistent.
    """

    finding_id: str
    """Canonical finding identifier."""

    owner: str
    """Raw owner name (e.g. ``"@auth-team"`` or ``"Alice Smith"``).  Same value
    as ``finding.owner``."""

    owner_node_id: str
    """Graph node ID of the owner (e.g. ``"team:@auth-team"`` or
    ``"owner:Alice Smith"``)."""

    severity: str
    """Severity string, e.g. ``"critical"``, ``"high"``.  Lowercase enum value."""

    severity_weight: float
    """Numeric weight for sorting / scoring (from ``Severity.weight``)."""

    reachability_status: str
    """One of ``"reachable"``, ``"unreachable"``, ``"unknown"``,
    ``"not_analyzed"``."""

    reachability_confidence: str
    """``"HIGH"``, ``"MEDIUM"``, ``"LOW"``, or ``"N/A"`` when not analyzed."""

    attack_path_ids: tuple[str, ...] = field(default_factory=tuple)
    """IDs of ``AttackPath`` records that lead to this finding (may be empty)."""

    evidence: "AnalysisEvidence | None" = field(default=None)
    """Optional provenance recording which artefacts contributed to this record."""

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "finding_id": self.finding_id,
            "owner": self.owner,
            "owner_node_id": self.owner_node_id,
            "severity": self.severity,
            "severity_weight": self.severity_weight,
            "reachability_status": self.reachability_status,
            "reachability_confidence": self.reachability_confidence,
            "attack_path_ids": list(self.attack_path_ids),
        }
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RiskRecord:
        evidence = None
        if "evidence" in data and data["evidence"] is not None:
            from codecto.intelligence.analysis_provenance import AnalysisEvidence
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        return cls(
            finding_id=data["finding_id"],
            owner=data["owner"],
            owner_node_id=data["owner_node_id"],
            severity=data["severity"],
            severity_weight=float(data["severity_weight"]),
            reachability_status=data.get("reachability_status", NOT_ANALYZED),
            reachability_confidence=data.get("reachability_confidence", "N/A"),
            attack_path_ids=tuple(data.get("attack_path_ids", [])),
            evidence=evidence,
        )


# ── OwnerRiskSummary ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class OwnerRiskSummary:
    """
    Aggregated risk for a single owner, enriched with reachability breakdown.

    This model is a superset of the per-owner dict returned by the legacy
    ``calculate_risk()``.  ``to_legacy_dict()`` returns only the original
    keys so ``ScanResult.metadata["risk_attribution"]`` callers are unaffected.
    """

    owner: str
    """Raw owner name.  Used as the key in ``RiskAttributionReport.owner_summaries``."""

    owner_node_id: str
    """Graph node ID (``"team:<name>"`` or ``"owner:<name>``)."""

    # ── Severity breakdown (legacy fields) ───────────────────────────────────
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0
    total_findings: int = 0
    risk_score: float = 0.0
    blast_radius_services: int = 0

    # ── Reachability breakdown (D2 additions) ─────────────────────────────────
    reachable_findings: int = 0
    """Findings confirmed reachable from at least one entrypoint."""

    unreachable_findings: int = 0
    """Findings confirmed unreachable (absence proven)."""

    unknown_findings: int = 0
    """Findings where reachability could not be determined."""

    not_analyzed_findings: int = 0
    """Findings for which no reachability report was available."""

    attack_path_count: int = 0
    """Total number of attack paths leading to findings owned by this owner."""

    evidence: "AnalysisEvidence | None" = field(default=None)
    """Optional provenance for this summary."""

    def to_legacy_dict(self) -> dict[str, Any]:
        """
        Return the pre-D2 ``calculate_risk()`` dict format.

        Key set is identical to the legacy output so no consumer needs changes.
        """
        return {
            "critical": self.critical,
            "high": self.high,
            "medium": self.medium,
            "low": self.low,
            "info": self.info,
            "total_findings": self.total_findings,
            "risk_score": self.risk_score,
            "blast_radius_services": self.blast_radius_services,
        }

    def to_dict(self) -> dict[str, Any]:
        """Full D2 serialization including reachability breakdown."""
        d: dict[str, Any] = {
            "owner": self.owner,
            "owner_node_id": self.owner_node_id,
            "critical": self.critical,
            "high": self.high,
            "medium": self.medium,
            "low": self.low,
            "info": self.info,
            "total_findings": self.total_findings,
            "risk_score": self.risk_score,
            "blast_radius_services": self.blast_radius_services,
            "reachable_findings": self.reachable_findings,
            "unreachable_findings": self.unreachable_findings,
            "unknown_findings": self.unknown_findings,
            "not_analyzed_findings": self.not_analyzed_findings,
            "attack_path_count": self.attack_path_count,
        }
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OwnerRiskSummary:
        evidence = None
        if "evidence" in data and data["evidence"] is not None:
            from codecto.intelligence.analysis_provenance import AnalysisEvidence
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        return cls(
            owner=data["owner"],
            owner_node_id=data.get("owner_node_id", f"team:{data['owner']}"),
            critical=int(data.get("critical", 0)),
            high=int(data.get("high", 0)),
            medium=int(data.get("medium", 0)),
            low=int(data.get("low", 0)),
            info=int(data.get("info", 0)),
            total_findings=int(data.get("total_findings", 0)),
            risk_score=float(data.get("risk_score", 0.0)),
            blast_radius_services=int(data.get("blast_radius_services", 0)),
            reachable_findings=int(data.get("reachable_findings", 0)),
            unreachable_findings=int(data.get("unreachable_findings", 0)),
            unknown_findings=int(data.get("unknown_findings", 0)),
            not_analyzed_findings=int(data.get("not_analyzed_findings", 0)),
            attack_path_count=int(data.get("attack_path_count", 0)),
            evidence=evidence,
        )


# ── RiskAttributionReport ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class RiskAttributionReport:
    """
    Full risk attribution report produced by Phase D2.

    Combines severity-weighted risk scores with graph-backed ownership and
    reachability analysis results.

    The ``records`` tuple is sorted deterministically:
    primary key ``severity_weight`` descending, secondary key ``finding_id``
    ascending, so identical inputs always produce identical output.

    ``owner_summaries`` maps raw owner names (the same strings stored in
    ``finding.owner``) to ``OwnerRiskSummary`` objects.  This matches the key
    space used by the legacy ``calculate_risk()`` output.
    """

    owner_summaries: dict[str, OwnerRiskSummary] = field(default_factory=dict)
    """Per-owner aggregated risk.  Keyed by raw owner name."""

    records: tuple[RiskRecord, ...] = field(default_factory=tuple)
    """All per-finding risk records, sorted by severity weight descending."""

    analysis_version: str = ANALYSIS_VERSION

    def to_legacy_dict(self) -> dict[str, dict[str, Any]]:
        """
        Return the pre-D2 ``{owner: {critical, high, …}}`` format.

        Preserves ``ScanResult.metadata["risk_attribution"]`` contract exactly.
        """
        return {name: s.to_legacy_dict() for name, s in self.owner_summaries.items()}

    def to_dict(self) -> dict[str, Any]:
        return {
            "analysis_version": self.analysis_version,
            "owner_summaries": {
                name: s.to_dict() for name, s in self.owner_summaries.items()
            },
            "records": [r.to_dict() for r in self.records],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RiskAttributionReport:
        summaries = {
            name: OwnerRiskSummary.from_dict(s)
            for name, s in data.get("owner_summaries", {}).items()
        }
        records = tuple(
            RiskRecord.from_dict(r) for r in data.get("records", [])
        )
        return cls(
            owner_summaries=summaries,
            records=records,
            analysis_version=data.get("analysis_version", ANALYSIS_VERSION),
        )


# ── Query helpers ─────────────────────────────────────────────────────────────

def risk_for_owner(
    report: RiskAttributionReport,
    owner: str,
) -> OwnerRiskSummary | None:
    """
    Return the ``OwnerRiskSummary`` for an owner name, or ``None`` if not found.

    The *owner* parameter is the raw owner name as stored in ``finding.owner``
    (e.g. ``"@auth-team"`` or ``"Alice Smith"`` or ``"Unknown"``), NOT the
    graph node ID.

    Args:
        report: The ``RiskAttributionReport`` to query.
        owner:  Raw owner name.

    Returns:
        ``OwnerRiskSummary`` for *owner*, or ``None``.
    """
    return report.owner_summaries.get(owner)


def findings_by_risk(
    report: RiskAttributionReport,
    min_score: float = 0.0,
    reachability_filter: str | None = None,
) -> list[RiskRecord]:
    """
    Return ``RiskRecord`` objects sorted by severity weight descending.

    Args:
        report:              The ``RiskAttributionReport`` to query.
        min_score:           Only include records with
                             ``severity_weight >= min_score``.
                             Default 0.0 (include all).
        reachability_filter: If given, only include records whose
                             ``reachability_status`` matches this string
                             (e.g. ``"reachable"``, ``"unreachable"``,
                             ``"unknown"``, ``"not_analyzed"``).

    Returns:
        Sorted list of ``RiskRecord`` objects.
    """
    result = [
        r for r in report.records
        if r.severity_weight >= min_score
        and (reachability_filter is None or r.reachability_status == reachability_filter)
    ]
    # Re-sort for stability after filtering (records are pre-sorted but filter
    # may remove leading entries).
    return sorted(result, key=lambda r: (-r.severity_weight, r.finding_id))


def attack_paths_by_risk(
    attack_paths: list["AttackPath"],
) -> list["AttackPath"]:
    """
    Sort attack paths by reachability confidence: HIGH first, then MEDIUM,
    then LOW.  Ties are broken by ``path.id`` for determinism.

    This is a pure sorting helper; it does not filter or modify paths.

    Args:
        attack_paths: List of ``AttackPath`` objects (from ``AttackPathBuilder``).

    Returns:
        New sorted list; original list is not mutated.
    """
    return sorted(
        attack_paths,
        key=lambda p: (
            _CONFIDENCE_ORDER.get(p.confidence.value if hasattr(p.confidence, "value") else str(p.confidence), 3),
            p.id,
        ),
    )
