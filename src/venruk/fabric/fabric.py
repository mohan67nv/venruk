"""GA-8A.1 EngineeringIntelligenceFabric — stabilized canonical API.

Organization-scale coordinator for Generation 2.
Routes queries, manages registry, coordinates OrganizationMemory.

Stabilization changes (GA-8A.1):
  - Single canonical method names (no dual stats/statistics)
  - Added notify_scan_complete(), stale_repositories()
  - Removed redundant organization_memory_provider() alias
  - Uses canonical OrganizationMemory from organization.py

GA-8B additions:
  - organization_knowledge() — federated knowledge across all repos
  - organization_entities() — all org-scoped entities
  - shared_capabilities() — entities present in multiple repos
"""
from __future__ import annotations

from typing import Any

from venruk.platform import PlatformScope, generate_id
from venruk.fabric import FabricConfig
from venruk.fabric.registry import RepositoryRegistry, RepositoryDescriptor
from venruk.fabric.organization import OrganizationMemory


class EngineeringIntelligenceFabric:
    """Organization-scale intelligence coordinator (GA-8A.1).

    The Fabric is the SINGLE entry point for Generation 2 consumers.
    It coordinates the RepositoryRegistry and OrganizationMemory,
    routes queries across the repository fleet, and provides a
    unified public API.

    Architecture
    ------------
    Fabric owns:  RepositoryRegistry + OrganizationMemory
    Delegates to: OrganizationMemory for federation
    Never:        Directly accesses per-repo internals

    Public API groups
    -----------------
    Repository Lifecycle:  register_repository(), remove_repository()
    Queries:               repositories(), repository()
    Organization:          organization_health(), summary()
    Intelligence:          search(), query()
    Observability:         statistics(), diagnostics(), metrics()
    Notifications:         notify_scan_complete()
    Staleness:             stale_repositories()
    """

    def __init__(self, config: FabricConfig | None = None) -> None:
        self._config = config or FabricConfig()
        self._registry = RepositoryRegistry()
        self._org_memory = OrganizationMemory(self._config.organization_id)

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def scope(self) -> PlatformScope:
        return PlatformScope.ORGANIZATION

    @property
    def registry(self) -> RepositoryRegistry:
        """The canonical repository registry."""
        return self._registry

    @property
    def organization_memory(self) -> OrganizationMemory:
        """The canonical organization memory (federated over all repos)."""
        return self._org_memory

    # ── Repository lifecycle ─────────────────────────────────────────────────

    def register_repository(self, descriptor: RepositoryDescriptor) -> RepositoryDescriptor:
        """Register a repository with the fabric.

        Registers in both the registry and organization memory.
        Returns the registered descriptor.
        """
        self._registry.register(descriptor)
        self._org_memory.register_repository(descriptor)
        return descriptor

    def remove_repository(self, repo_id: str) -> None:
        """Remove a repository from registry and organization memory."""
        self._registry.remove(repo_id)
        self._org_memory.deregister_repository(repo_id)

    def notify_scan_complete(
        self,
        repo_id: str,
        scan_id: str,
        memory: Any = None,
    ) -> None:
        """Notify the fabric that a repository scan has completed.

        This is the standard ingest entry point for GA-8B intelligence engines.
        Updates the repository's last_scan metadata and ingests the scan
        into OrganizationMemory.

        Parameters
        ----------
        repo_id:  the repository that was scanned
        scan_id:  the scan identifier
        memory:   optional RepositoryMemory from the completed scan.
                  If provided, ingested into OrganizationMemory.
        """
        import dataclasses, datetime as dt
        desc = self._registry.lookup(repo_id)
        if desc is not None:
            updated = dataclasses.replace(
                desc,
                last_scan=dt.datetime.now(dt.UTC),
                scan_count=desc.scan_count + 1,
                status="active",
            )
            self._registry.register(updated)
        if memory is not None:
            self._org_memory.ingest_scan(repo_id, memory)

    # ── Repository queries ───────────────────────────────────────────────────

    def repositories(self) -> tuple[RepositoryDescriptor, ...]:
        """All registered repository descriptors."""
        return self._registry.all_repositories()

    def repository(self, repo_id: str) -> RepositoryDescriptor | None:
        """Look up a specific repository by ID. O(1)."""
        return self._registry.lookup(repo_id)

    def stale_repositories(self, days: int = 30) -> tuple[RepositoryDescriptor, ...]:
        """Repositories that have not been scanned within the staleness window."""
        import datetime as dt
        now = dt.datetime.now(dt.UTC)
        threshold = now - dt.timedelta(days=days)
        result = []
        for d in self._registry.all_repositories():
            if d.last_scan is None:
                result.append(d)
            elif d.last_scan < threshold:
                result.append(d)
        return tuple(result)

    # ── Organization queries ─────────────────────────────────────────────────

    def organization_health(self) -> dict[str, Any]:
        """Organization health indicators."""
        stats = self._registry.statistics()
        return {
            "organization_id": self._config.organization_id,
            "total_repos": stats["total_repos"],
            "active_repos": stats["active"],
            "stale_repos": stats["stale"],
            "archived_repos": stats["archived"],
            "failed_repos": stats["failed"],
            "health": "healthy" if stats["active"] > 0 else "empty",
        }

    def summary(self) -> dict[str, Any]:
        """Organization summary for dashboards."""
        stats = self._registry.statistics()
        mem_summary = self._org_memory.summary()
        return {
            "organization_id": self._config.organization_id,
            "total_repositories": stats["total_repos"],
            "active_repos": stats["active"],
            "stale_repos": stats["stale"],
            "total_entities": mem_summary.total_entities,
            "total_edges": mem_summary.total_edges,
            "scope": self.scope.value,
        }

    # ── Federation queries (skeleton — GA-8B implements) ─────────────────────

    def organization_knowledge(
        self, entity_types: tuple[str, ...] = ()
    ) -> "KnowledgeFederationResult":
        """Federate knowledge across all active repositories.

        Delegates to KnowledgeFederationEngine. Returns a
        KnowledgeFederationResult with all discovered organization entities
        and detected conflicts. RepositoryMemory remains authoritative.

        Parameters
        ----------
        entity_types: optional filter; empty = include all entity types
        """
        from venruk.fabric.knowledge_engine import KnowledgeFederationEngine
        from venruk.fabric.knowledge import KnowledgeFederationResult
        engine = KnowledgeFederationEngine()
        return engine.federate(
            repo_memories=self._org_memory.repository_memories(),
            organization_id=self._config.organization_id,
            entity_types=entity_types,
        )

    def organization_entities(
        self, entity_types: tuple[str, ...] = ()
    ) -> "tuple[OrganizationEntity, ...]":
        """All organization-scoped entities federated from all repos."""
        from venruk.fabric.knowledge import OrganizationEntity
        return self.organization_knowledge(entity_types=entity_types).entities

    def shared_capabilities(self) -> "tuple[OrganizationEntity, ...]":
        """Entities present in more than one repository — potential duplicates."""
        return self.organization_knowledge().shared_entities

    def knowledge_summary(self) -> dict[str, Any]:
        """Summary of organization knowledge for dashboards."""
        result = self.organization_knowledge()
        return {
            "organization_id": self._config.organization_id,
            "total_entities": result.entities_found,
            "shared_entities": len(result.shared_entities),
            "sources_count": result.sources_count,
            "conflicts": result.conflicts_found,
        }

    # ── GA-8C: Organization reasoning ────────────────────────────────────────

    def organization_reasoning(self) -> "OrganizationReasoningResult":
        """Run deterministic organization-level reasoning over federated knowledge.

        Delegates to OrganizationReasoningEngine. Applies 5 rules:
          - Duplication: same capability in 3+ repos
          - Ownership gap: shared entity without team owner
          - Standard divergence: same type in 4+ repos
          - Repository isolation: repos sharing nothing
          - Knowledge concentration: entity in 70%+ repos

        Returns an OrganizationReasoningResult with decisions, insights,
        and recommendations. RepositoryReasoning remains authoritative for
        per-repo conclusions.
        """
        from venruk.fabric.reasoning_engine import OrganizationReasoningEngine
        from venruk.fabric.reasoning import OrganizationReasoningResult
        fed = self.organization_knowledge()
        engine = OrganizationReasoningEngine()
        return engine.reason(fed, organization_id=self._config.organization_id)

    def organization_decisions(self) -> "tuple[OrganizationDecision, ...]":
        """All organization-level engineering decisions."""
        from venruk.fabric.reasoning import OrganizationDecision
        return self.organization_reasoning().decisions

    def organization_recommendations(self) -> "tuple[OrganizationRecommendation, ...]":
        """All actionable organization-level engineering recommendations."""
        from venruk.fabric.reasoning import OrganizationRecommendation
        return self.organization_reasoning().recommendations

    def organization_insights(self) -> "tuple[OrganizationInsight, ...]":
        """All descriptive organization-level engineering insights."""
        from venruk.fabric.reasoning import OrganizationInsight
        return self.organization_reasoning().insights

    def search(self, query: str, repo_ids: tuple[str, ...] = ()) -> dict[str, Any]:
        """Federated search across repositories (skeleton)."""
        target_repos = repo_ids or tuple(
            r.repo_id for r in self._registry.active_repositories()
        )
        return {
            "query": query,
            "total_repos_searched": len(target_repos),
            "results": [],
            "federated": True,
        }

    def query(
        self,
        query_type: str,
        target: str = "",
        repo_ids: tuple[str, ...] = (),
    ) -> dict[str, Any]:
        """Cross-repository query (skeleton — GA-8B implements)."""
        target_repos = repo_ids or tuple(
            r.repo_id for r in self._registry.active_repositories()
        )
        return {
            "query_type": query_type,
            "target": target,
            "repos_queried": len(target_repos),
            "results": [],
        }

    # ── Observability ────────────────────────────────────────────────────────

    def statistics(self) -> dict[str, Any]:
        """Full statistics across the fabric."""
        return self._registry.statistics()

    def diagnostics(self) -> dict[str, Any]:
        """Fabric diagnostics — health check for all components."""
        mem_summary = self._org_memory.summary()
        return {
            "organization_id": self._config.organization_id,
            "registered_repos": len(self._registry.all_repositories()),
            "active_repos": len(self._registry.active_repositories()),
            "total_entities_federated": mem_summary.total_entities,
            "scope": self.scope.value,
            "healthy": True,
        }

    def metrics(self) -> dict[str, Any]:
        """Performance metrics snapshot."""
        stats = self._registry.statistics()
        return {
            "registry_size": stats["total_repos"],
            "memory_repos": len(self._org_memory.repository_ids()),
            "scope": self.scope.value,
        }

    # ── GA-8D: Organization Intelligence Platform ────────────────────────────

    def organization_health_report(self) -> Any:
        """Compute deterministic organization health across 4 dimensions."""
        from venruk.fabric.health import OrganizationHealthEngine
        engine = OrganizationHealthEngine()
        return engine.compute(
            self._registry.statistics(),
            self.organization_knowledge(),
            self.organization_reasoning(),
            self._config.organization_id,
        )

    def organization_portfolio(self) -> Any:
        """Engineering portfolio view across repositories."""
        from venruk.fabric.portfolio import EngineeringPortfolioEngine
        return EngineeringPortfolioEngine().compute(
            self._registry, self.organization_knowledge(), self._config.organization_id,
        )

    def organization_risks(self) -> Any:
        """Aggregated risk summary from decisions and knowledge conflicts."""
        from venruk.fabric.risk import OrganizationRiskEngine
        return OrganizationRiskEngine().compute(
            self.organization_reasoning(), self.organization_knowledge(),
            self._config.organization_id,
        )

    def organization_search(self, query: str, filters: dict | None = None) -> Any:
        """Unified search across repositories, entities, and decisions."""
        from venruk.fabric.search import OrganizationSearchEngine
        return OrganizationSearchEngine().search(
            query, self._registry,
            federation_result=self.organization_knowledge(),
            reasoning_result=self.organization_reasoning(),
            filters=filters,
        )

    def organization_dashboard(self) -> dict[str, Any]:
        """Unified dashboard data for the organization intelligence platform."""
        health = self.organization_health_report()
        risks = self.organization_risks()
        reasoning = self.organization_reasoning()
        portfolio = self.organization_portfolio()
        return {
            "organization_id": self._config.organization_id,
            "health": {"overall_score": health.overall_score, "overall_label": health.overall_label,
                       "active_repos": health.active_repos, "total_repos": health.total_repos},
            "portfolio": {"total_repos": portfolio.total_repos, "domains": len(portfolio.domains),
                          "unique_teams": portfolio.unique_teams, "shared_entities": portfolio.shared_entities},
            "risks": {"total": risks.total_risks, "critical": risks.critical_risks, "high": risks.high_risks},
            "decisions": {"total": len(reasoning.decisions), "high_priority": len(reasoning.high_priority_decisions)},
            "recommendations": {"total": len(reasoning.recommendations)},
        }

    def organization_diagnostics(self) -> Any:
        """Structured diagnostics for the organization platform."""
        from venruk.fabric.risk import OrganizationDiagnostics
        stats = self._registry.statistics()
        return OrganizationDiagnostics(
            organization_id=self._config.organization_id,
            registry_available=True,
            federation_healthy=True,
            reasoning_healthy=True,
            total_repos_registered=stats["total_repos"],
            active_repos_count=stats["active"],
        )

    def organization_metrics(self) -> Any:
        """Performance and usage metrics for the organization platform."""
        from venruk.fabric.risk import OrganizationMetrics
        stats = self._registry.statistics()
        fed = self.organization_knowledge()
        reas = self.organization_reasoning()
        return OrganizationMetrics(
            total_repos=stats["total_repos"],
            active_repos=stats["active"],
            total_entities=fed.entities_found,
            total_decisions=len(reas.decisions),
            total_risks=len(reas.decisions) + fed.conflicts_found,
        )

    # ── GA-8D Completion: missing Fabric APIs ─────────────────────────────────

    def organization_reports(self) -> Any:
        """Generate all organization reports."""
        from venruk.fabric.completion import (
            OrganizationSummary, ExecutiveSummary, HealthReport, RiskReport,
            RecommendationReport, PortfolioReport, ArchitectureReport,
        )
        health = self.organization_health_report()
        reasoning = self.organization_reasoning()
        risks = self.organization_risks()
        portfolio = self.organization_portfolio()
        knowledge = self.organization_knowledge()
        return {
            "summary": OrganizationSummary(
                identity=generate_id("orgsummary", self._config.organization_id, scope=PlatformScope.ORGANIZATION),
                organization_id=self._config.organization_id,
                total_repos=self._registry.statistics()["total_repos"],
                active_repos=self._registry.statistics()["active"],
                health_score=health.overall_score,
                total_entities=knowledge.entities_found,
                total_risks=risks.total_risks,
                total_recommendations=len(reasoning.recommendations),
            ),
            "health": HealthReport(
                identity=generate_id("healthreport", self._config.organization_id, scope=PlatformScope.ORGANIZATION),
                organization_id=self._config.organization_id,
                overall_score=health.overall_score,
                overall_label=health.overall_label,
            ),
            "risk": RiskReport(
                identity=generate_id("riskreport", self._config.organization_id, scope=PlatformScope.ORGANIZATION),
                organization_id=self._config.organization_id,
                total_risks=risks.total_risks,
                critical=risks.critical_risks,
                high=risks.high_risks,
            ),
            "recommendations": RecommendationReport(
                identity=generate_id("recreport", self._config.organization_id, scope=PlatformScope.ORGANIZATION),
                organization_id=self._config.organization_id,
                total_recommendations=len(reasoning.recommendations),
            ),
        }

    def organization_summary(self) -> Any:
        """Canonical organization summary as PlatformResult."""
        from venruk.fabric.completion import OrganizationSummary
        health = self.organization_health_report()
        knowledge = self.organization_knowledge()
        risks = self.organization_risks()
        reasoning = self.organization_reasoning()
        stats = self._registry.statistics()
        return OrganizationSummary(
            identity=generate_id("orgsummary", self._config.organization_id, scope=PlatformScope.ORGANIZATION),
            organization_id=self._config.organization_id,
            total_repos=stats["total_repos"],
            active_repos=stats["active"],
            health_score=health.overall_score,
            total_entities=knowledge.entities_found,
            total_risks=risks.total_risks,
            total_recommendations=len(reasoning.recommendations),
        )

    def capability_explorer(self) -> Any:
        """Access the CapabilityExplorer for browsing org capabilities."""
        from venruk.fabric.completion import CapabilityExplorer
        return CapabilityExplorer().browse(self.organization_knowledge())

    def recommendation_center(self) -> Any:
        """Access the RecommendationCenter for grouped recommendations."""
        from venruk.fabric.completion import RecommendationCenter
        return RecommendationCenter().summary(self.organization_reasoning())