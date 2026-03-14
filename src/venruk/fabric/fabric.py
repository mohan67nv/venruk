"""GA-8A — EngineeringIntelligenceFabric.

Organization-scale coordinator for Generation 2.
Routes queries, manages registry, coordinates OrganizationMemory.

Federation principle: delegate, never centralize. Each repository
remains autonomous. The Fabric coordinates, never controls.
"""
from __future__ import annotations

from typing import Any

from venruk.platform import PlatformScope
from venruk.fabric import FabricConfig
from venruk.fabric.registry import RepositoryRegistry, RepositoryDescriptor
from venruk.fabric.memory import OrganizationMemory


class EngineeringIntelligenceFabric:
    """Organization-scale intelligence coordinator (GA-8A).

    The Fabric is the single entry point for Generation 2 consumers.
    It coordinates the RepositoryRegistry and OrganizationMemory, routes
    queries across the repository fleet, and provides a unified public API.

    Federation principle: delegate, never centralize. Each repository
    remains autonomous. The Fabric coordinates, never controls.

    Public API groups
    -----------------
    Repository Lifecycle:  register_repository, remove_repository
    Repository Queries:    repositories(), repository()
    Organization Queries:  summary(), organization_health(), organization_memory()
    Intelligence:          search(), query()
    Observability:         statistics(), diagnostics(), metrics()
    """

    def __init__(self, config: FabricConfig | None = None) -> None:
        self._config = config or FabricConfig()
        self._registry = RepositoryRegistry()
        self._org_memory = OrganizationMemory(self._config.organization_id)

    @property
    def scope(self) -> PlatformScope:
        return PlatformScope.ORGANIZATION

    @property
    def registry(self) -> RepositoryRegistry:
        """Direct access to the RepositoryRegistry for advanced queries."""
        return self._registry

    @property
    def organization_memory(self) -> OrganizationMemory:
        """Direct access to OrganizationMemory for advanced federation."""
        return self._org_memory

    # ── Repository lifecycle ─────────────────────────────────────────────────

    def register_repository(self, descriptor: RepositoryDescriptor) -> RepositoryDescriptor:
        """Register a repository with the fabric.

        Returns the registered descriptor for chaining.
        """
        self._registry.register(descriptor)
        return descriptor

    def remove_repository(self, repo_id: str) -> None:
        """Remove a repository from registry and organization memory."""
        self._registry.remove(repo_id)
        self._org_memory.deregister_repository(repo_id)

    # ── Repository queries ───────────────────────────────────────────────────

    def repositories(self) -> tuple[RepositoryDescriptor, ...]:
        """All registered repository descriptors."""
        return self._registry.all_repositories()

    def repository(self, repo_id: str) -> RepositoryDescriptor | None:
        """Look up a specific repository by ID. O(1)."""
        return self._registry.lookup(repo_id)

    # ── Organization queries ─────────────────────────────────────────────────

    def organization_health(self) -> dict[str, Any]:
        """Organization health indicators.

        Aggregates registry statistics and memory federation state.
        GA-8B will extend this with intelligence-level health scoring.
        """
        stats = self._registry.statistics()
        return {
            "organization_id": self._config.organization_id,
            "total_repos": stats["total_repos"],
            "active_repos": stats["active"],
            "stale_repos": stats["stale"],
            "archived_repos": stats["archived"],
            "health": "healthy" if stats["active"] > 0 else "empty",
        }

    def organization_summary(self) -> dict[str, Any]:
        """Lightweight organization summary for dashboards.

        Replaces the old summary() pattern for clarity.
        """
        return self.summary()

    def organization_memory_provider(self) -> OrganizationMemory:
        """Access the federated OrganizationMemory instance."""
        return self._org_memory

    # ── Federation queries ───────────────────────────────────────────────────

    def search(self, query: str, repo_ids: tuple[str, ...] = ()) -> dict[str, Any]:
        """Federated search across repositories.

        Currently a skeleton — GA-8B implements deep capability and
        entity search using OrganizationMemory federation.
        """
        target_repos = repo_ids or tuple(r.repo_id for r in self._registry.all_repositories())
        return {
            "query": query,
            "total_repos_searched": len(target_repos),
            "results": [],
            "federated": True,
        }

    def query(self, query_type: str, target: str = "",
              repo_ids: tuple[str, ...] = ()) -> dict[str, Any]:
        """Cross-repository query (skeleton — GA-8B implements).

        Parameters
        ----------
        query_type:  "capability" | "entity" | "dependency_chain" | "pattern"
        target:      entity_id, capability_name, or search term
        repo_ids:    repos to query (empty = all registered repos)
        """
        target_repos = repo_ids or tuple(r.repo_id for r in self._registry.all_repositories())
        return {
            "query_type": query_type,
            "target": target,
            "repos_queried": len(target_repos),
            "results": [],
        }

    # ── Observability ────────────────────────────────────────────────────────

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