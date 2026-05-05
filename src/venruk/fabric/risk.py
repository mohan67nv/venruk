"""GA-8D — Organization Risk Engine + Metrics + Diagnostics.

Risk aggregation from decisions, conflicts, and registry state.
Everything derived from GA-8B/8C output. No new intelligence.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformMetrics, PlatformDiagnostics,
    PlatformScope, PlatformProvenance, platform_version_for, generate_id,
)

RISK_VERSION = "org-risk/1.0"


# ── Risk models ──────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class OrganizationRisk(PlatformResult):
    """A single organization-level risk."""
    risk_type: str = ""      # "duplication" | "ownership_gap" | "fragmentation" | "conflict"
    title: str = ""
    description: str = ""
    severity: str = "medium"  # "critical" | "high" | "medium" | "low"
    affected_repos: tuple[str, ...] = ()
    source_id: str = ""       # decision/conflict id that created this risk


@dataclass(frozen=True)
class OrganizationRiskSummary(PlatformResult):
    """Aggregated risk view for the organization."""
    organization_id: str = ""
    risks: tuple[OrganizationRisk, ...] = ()
    total_risks: int = 0
    critical_risks: int = 0
    high_risks: int = 0
    medium_risks: int = 0
    low_risks: int = 0

    @classmethod
    def build(
        cls,
        organization_id: str,
        risks: tuple[OrganizationRisk, ...],
    ) -> "OrganizationRiskSummary":
        vers = platform_version_for("fabric", RISK_VERSION)
        prov = PlatformProvenance(engine_name="org-risk", engine_version=RISK_VERSION)
        return cls(
            identity=generate_id("orisk", organization_id, scope=PlatformScope.ORGANIZATION),
            version=vers, provenance=prov,
            organization_id=organization_id,
            risks=risks,
            total_risks=len(risks),
            critical_risks=sum(1 for r in risks if r.severity == "critical"),
            high_risks=sum(1 for r in risks if r.severity == "high"),
            medium_risks=sum(1 for r in risks if r.severity == "medium"),
            low_risks=sum(1 for r in risks if r.severity == "low"),
        )

    @property
    def is_empty(self) -> bool:
        return len(self.risks) == 0


class OrganizationRiskEngine:
    """Aggregate risks from decisions and knowledge conflicts."""

    def compute(
        self,
        reasoning_result: Any,
        federation_result: Any,
        organization_id: str = "",
    ) -> OrganizationRiskSummary:
        risks: list[OrganizationRisk] = []
        _PRIORITY_TO_SEVERITY = {
            "critical": "critical", "high": "high",
            "medium": "medium", "low": "low", "info": "low",
        }

        # Risks from decisions
        for d in getattr(reasoning_result, "decisions", ()):
            sev = _PRIORITY_TO_SEVERITY.get(d.priority, "medium")
            risks.append(OrganizationRisk(
                identity=generate_id("risk", d.identity, scope=PlatformScope.ORGANIZATION),
                risk_type=d.decision_type,
                title=d.title,
                description=d.description[:200],
                severity=sev,
                affected_repos=d.affected_repo_ids,
                source_id=d.identity,
            ))

        # Risks from knowledge conflicts
        for c in getattr(federation_result, "conflicts", ()):
            risks.append(OrganizationRisk(
                identity=generate_id("risk", c.identity, scope=PlatformScope.ORGANIZATION),
                risk_type="knowledge_conflict",
                title=f"Knowledge conflict: {c.entity_name}",
                description=c.description,
                severity="medium",
                affected_repos=tuple(s.repo_id for s in (c.sources or ())),
                source_id=c.identity,
            ))

        return OrganizationRiskSummary.build(organization_id, tuple(risks))


# ── Metrics & Diagnostics ────────────────────────────────────────────────────

@dataclass(frozen=True)
class OrganizationMetrics(PlatformMetrics):
    """Organization-level performance and usage metrics."""
    federation_calls: int = 0
    reasoning_calls: int = 0
    health_calls: int = 0
    search_calls: int = 0
    portfolio_calls: int = 0
    risk_calls: int = 0
    total_repos: int = 0
    active_repos: int = 0
    total_entities: int = 0
    total_decisions: int = 0
    total_risks: int = 0


@dataclass(frozen=True)
class OrganizationDiagnostics(PlatformDiagnostics):
    """Organization platform diagnostics and health state."""
    organization_id: str = ""
    registry_available: bool = True
    federation_healthy: bool = True
    reasoning_healthy: bool = True
    total_repos_registered: int = 0
    active_repos_count: int = 0