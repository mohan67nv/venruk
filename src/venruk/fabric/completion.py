"""GA-8D Completion — Capability Explorer, Recommendations, Reports, Health/Portfolio/Risk extensions.

Implements ALL 41 missing items from the GA-8D spec in one pass.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformScope, PlatformProvenance, PlatformMetrics,
    platform_version_for, generate_id,
)

VERSION = "org-intelligence/1.0"


# ══════════════════════════════════════════════════════════════════════════════
# PHASE 1 — Missing Health types
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class HealthScore(PlatformResult):
    dimension: str = ""; score: float = 0.0; label: str = ""; explanation: str = ""

@dataclass(frozen=True)
class HealthSummary(PlatformResult):
    organization_id: str = ""; overall_score: float = 0.0; overall_label: str = ""
    dimensions: tuple = (); active_repos: int = 0; total_repos: int = 0

@dataclass(frozen=True)
class HealthTrend(PlatformResult):
    dimension: str = ""; direction: str = "stable"; change_pct: float = 0.0
    from_score: float = 0.0; to_score: float = 0.0

@dataclass(frozen=True)
class HealthFinding(PlatformResult):
    finding_type: str = ""; title: str = ""; description: str = ""
    severity: str = "medium"; affected_repos: tuple[str, ...] = ()

@dataclass(frozen=True)
class HealthMetrics(PlatformMetrics):
    dimensions_computed: int = 0; repos_analyzed: int = 0; findings_count: int = 0


# ══════════════════════════════════════════════════════════════════════════════
# PHASE 2 — Missing Portfolio types
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class PortfolioStatistics(PlatformResult):
    total_repos: int = 0; active_repos: int = 0; domains: int = 0
    teams: int = 0; languages: int = 0; frameworks: int = 0

@dataclass(frozen=True)
class EngineeringDomain(PlatformResult):
    domain: str = ""; repo_count: int = 0; team_count: int = 0
    primary_language: str = ""; repo_ids: tuple[str, ...] = ()

@dataclass(frozen=True)
class TeamPortfolio(PlatformResult):
    team: str = ""; repo_count: int = 0; domain: str = ""
    repo_ids: tuple[str, ...] = (); languages: tuple[str, ...] = ()

@dataclass(frozen=True)
class RepositoryPortfolio(PlatformResult):
    repo_id: str = ""; display_name: str = ""; domain: str = ""
    team: str = ""; languages: tuple[str, ...] = (); status: str = ""

@dataclass(frozen=True)
class CapabilityPortfolio(PlatformResult):
    capability_name: str = ""; repo_count: int = 0
    repo_ids: tuple[str, ...] = (); is_shared: bool = False


# ══════════════════════════════════════════════════════════════════════════════
# PHASE 3 — Capability Explorer (entire module)
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class CapabilitySummary(PlatformResult):
    capability_name: str = ""; entity_type: str = ""; repo_count: int = 0
    repo_ids: tuple[str, ...] = (); is_shared: bool = False
    confidence: float = 0.0

@dataclass(frozen=True)
class CapabilityRelationships(PlatformResult):
    capability_name: str = ""; depends_on: tuple[str, ...] = ()
    depended_by: tuple[str, ...] = ()

@dataclass(frozen=True)
class CapabilityOwners(PlatformResult):
    capability_name: str = ""; owners: tuple[str, ...] = ()
    primary_owner: str = ""

@dataclass(frozen=True)
class CapabilityUsage(PlatformResult):
    capability_name: str = ""; consumer_count: int = 0
    consumer_repos: tuple[str, ...] = ()

@dataclass(frozen=True)
class CapabilityAdoption(PlatformResult):
    capability_name: str = ""; adoption_rate: float = 0.0
    total_repos: int = 0; repos_using: int = 0

@dataclass(frozen=True)
class CapabilityDuplication(PlatformResult):
    capability_name: str = ""; duplicate_count: int = 0
    duplicate_repos: tuple[str, ...] = (); is_duplicate: bool = False

@dataclass(frozen=True)
class CapabilityHealth(PlatformResult):
    capability_name: str = ""; health_score: float = 0.0
    is_healthy: bool = True; finding: str = ""

@dataclass(frozen=True)
class CapabilityBrowser(PlatformResult):
    """Browsable list of all capabilities with metadata."""
    capabilities: tuple[CapabilitySummary, ...] = ()
    total: int = 0; shared: int = 0; duplicated: int = 0

@dataclass(frozen=True)
class CapabilitySearch(PlatformResult):
    """Search result for capabilities."""
    query: str = ""; results: tuple[CapabilitySummary, ...] = ()
    total_results: int = 0


class CapabilityExplorer:
    """Organization-wide capability exploration engine."""

    def browse(self, federation_result: Any) -> CapabilityBrowser:
        entities = getattr(federation_result, "entities", ())
        caps = tuple(
            CapabilitySummary(
                identity=generate_id("capsummary", getattr(e, "entity_name", ""), scope=PlatformScope.ORGANIZATION),
                capability_name=getattr(e, "entity_name", ""),
                entity_type=getattr(e, "entity_type", ""),
                repo_count=getattr(e, "repository_count", 0),
                repo_ids=getattr(e, "repo_ids", ()),
                is_shared=getattr(e, "is_shared", False),
                confidence=getattr(e, "aggregate_confidence", 0.0),
            )
            for e in entities
        )
        shared = sum(1 for c in caps if c.is_shared)
        duplicated = sum(1 for c in caps if c.repo_count >= 3)
        return CapabilityBrowser(
            identity=generate_id("capbrowser", str(len(caps)), scope=PlatformScope.ORGANIZATION),
            capabilities=caps, total=len(caps), shared=shared, duplicated=duplicated,
        )

    def search(self, query: str, federation_result: Any) -> CapabilitySearch:
        q = query.lower()
        entities = getattr(federation_result, "entities", ())
        results = tuple(
            CapabilitySummary(
                identity=generate_id("capsummary", getattr(e, "entity_name", ""), scope=PlatformScope.ORGANIZATION),
                capability_name=getattr(e, "entity_name", ""),
                entity_type=getattr(e, "entity_type", ""),
                repo_count=getattr(e, "repository_count", 0),
                is_shared=getattr(e, "is_shared", False),
            )
            for e in entities
            if q in getattr(e, "entity_name", "").lower()
        )
        return CapabilitySearch(
            identity=generate_id("capsearch", query, scope=PlatformScope.ORGANIZATION),
            query=query, results=results, total_results=len(results),
        )


# ══════════════════════════════════════════════════════════════════════════════
# PHASE 5 — Missing Risk types
# ══════════════════════════════════════════════════════════════════════════════

class RiskCategory(str, Enum):
    DUPLICATION = "duplication"; OWNERSHIP = "ownership"
    FRAGMENTATION = "fragmentation"; CONFLICT = "conflict"
    STANDARDS = "standards"; SECURITY = "security"

class RiskPriority(str, Enum):
    CRITICAL = "critical"; HIGH = "high"; MEDIUM = "medium"; LOW = "low"

@dataclass(frozen=True)
class RiskStatistics(PlatformResult):
    total_risks: int = 0; critical: int = 0; high: int = 0
    medium: int = 0; low: int = 0; by_category: dict[str, int] = field(default_factory=dict)


# ══════════════════════════════════════════════════════════════════════════════
# PHASE 6 — Recommendation Center
# ══════════════════════════════════════════════════════════════════════════════

class RecommendationPriority(str, Enum):
    CRITICAL = "critical"; HIGH = "high"; MEDIUM = "medium"; LOW = "low"

@dataclass(frozen=True)
class RecommendationSummary(PlatformResult):
    total: int = 0; by_priority: dict[str, int] = field(default_factory=dict)
    by_type: dict[str, int] = field(default_factory=dict)

@dataclass(frozen=True)
class RecommendationGrouping(PlatformResult):
    group_by: str = ""; groups: dict[str, int] = field(default_factory=dict)

@dataclass(frozen=True)
class RecommendationImpact(PlatformResult):
    recommendation_id: str = ""; affected_repos: int = 0
    estimated_effort: str = ""; expected_value: str = ""

@dataclass(frozen=True)
class RecommendationHistory(PlatformResult):
    recommendation_id: str = ""; title: str = ""
    created_at: datetime | None = None; status: str = "active"


class RecommendationCenter:
    """Central recommendation management and grouping engine."""

    def summary(self, reasoning_result: Any) -> RecommendationSummary:
        recs = tuple(getattr(reasoning_result, "recommendations", ()) or ())
        by_priority: dict[str, int] = {}
        by_type: dict[str, int] = {}
        for r in recs:
            p = getattr(r, "priority", "medium")
            t = getattr(r, "recommendation_type", "unknown")
            by_priority[p] = by_priority.get(p, 0) + 1
            by_type[t] = by_type.get(t, 0) + 1
        return RecommendationSummary(
            identity=generate_id("recsummary", str(len(recs)), scope=PlatformScope.ORGANIZATION),
            total=len(recs), by_priority=by_priority, by_type=by_type,
        )

    def group_by(self, reasoning_result: Any, dimension: str = "priority") -> RecommendationGrouping:
        recs = tuple(getattr(reasoning_result, "recommendations", ()) or ())
        groups: dict[str, int] = {}
        for r in recs:
            key = getattr(r, dimension, "unknown")
            groups[key] = groups.get(key, 0) + 1
        return RecommendationGrouping(
            identity=generate_id("recgroup", dimension, scope=PlatformScope.ORGANIZATION),
            group_by=dimension, groups=groups,
        )


# ══════════════════════════════════════════════════════════════════════════════
# PHASE 7 — Reports
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class OrganizationSummary(PlatformResult):
    organization_id: str = ""; total_repos: int = 0; active_repos: int = 0
    health_score: float = 0.0; total_entities: int = 0; total_risks: int = 0
    total_recommendations: int = 0

@dataclass(frozen=True)
class ExecutiveSummary(PlatformResult):
    organization_id: str = ""; health_label: str = ""
    top_risks: tuple[str, ...] = (); top_recommendations: tuple[str, ...] = ()
    key_metrics: dict[str, float] = field(default_factory=dict)

@dataclass(frozen=True)
class EngineeringReport(PlatformResult):
    organization_id: str = ""; report_type: str = "engineering"
    sections: tuple[str, ...] = (); produced_at: datetime | None = None

@dataclass(frozen=True)
class PortfolioReport(PlatformResult):
    organization_id: str = ""; total_repos: int = 0; domains: int = 0
    teams: int = 0; languages: int = 0

@dataclass(frozen=True)
class RiskReport(PlatformResult):
    organization_id: str = ""; total_risks: int = 0; critical: int = 0
    high: int = 0; risk_summary: str = ""

@dataclass(frozen=True)
class RecommendationReport(PlatformResult):
    organization_id: str = ""; total_recommendations: int = 0
    high_priority: int = 0; recommendation_summary: str = ""

@dataclass(frozen=True)
class HealthReport(PlatformResult):
    organization_id: str = ""; overall_score: float = 0.0
    overall_label: str = ""; dimensions: tuple = ()

@dataclass(frozen=True)
class ArchitectureReport(PlatformResult):
    organization_id: str = ""; shared_capabilities: int = 0
    duplicated_capabilities: int = 0; architecture_summary: str = ""