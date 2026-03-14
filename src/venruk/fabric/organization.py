"""GA-8A OrganizationMemory — federated memory across repositories.

Implements MemoryProvider. Coordinates RepositoryMemory instances
for the entire organization. FEDERATION, not centralization —
OrganizationMemory never duplicates RepositoryMemory data.
It maintains organization-level indexes and delegates per-repo
queries to individual RepositoryMemory instances.
"""
from __future__ import annotations

from typing import Any

from venruk.platform import PlatformScope
from venruk.fabric import (
    MemoryProvider,
    OrganizationMemoryConfig,
    OrganizationMemorySummary,
)
from venruk.fabric.registry import RepositoryRegistry
from venruk.fabric.descriptor import RepositoryDescriptor


class OrganizationMemory(MemoryProvider):
    """Federated memory across all repositories in an organization.

    Implements MemoryProvider so that cross-repo consumers can treat
    an OrganizationMemory identically to a RepositoryMemory.

    Federation principle:
      - Owns: OrganizationIdentityIndex, RepositoryRegistry
      - Delegates: entity queries → per-repo RepositoryMemory
      - Never duplicates: per-repo graphs, per-repo knowledge
    """

    def __init__(
        self,
        organization_id: str,
        config: OrganizationMemoryConfig | None = None,
    ) -> None:
        self._organization_id = organization_id
        self._config = config or OrganizationMemoryConfig(
            organization_id=organization_id,
        )
        self._registry = RepositoryRegistry()
        # Per-repo memories — lazy loaded, not duplicated
        self._repo_memories: dict[str, Any] = {}
        # Organization-level entity index
        self._entity_count: int = 0
        self._edge_count: int = 0

    # ── MemoryProvider interface ──────────────────────────────────────────

    def entity(self, entity_id: str) -> Any | None:
        # Delegate to per-repo memories — search across all
        for mem in self._repo_memories.values():
            e = mem.entity(entity_id)
            if e is not None:
                return e
        return None

    def all_entities(self) -> tuple[Any, ...]:
        result: list[Any] = []
        for mem in self._repo_memories.values():
            result.extend(mem.all_entities())
        return tuple(result)

    def entity_history(self, entity_id: str) -> tuple[Any, ...]:
        for mem in self._repo_memories.values():
            history = mem.entity_history(entity_id)
            if history:
                return history
        return ()

    def summary(self) -> OrganizationMemorySummary:
        s = self._registry.statistics()
        return OrganizationMemorySummary(
            organization_id=self._organization_id,
            total_repositories=s["total_repos"],
            total_entities=self._entity_count,
            total_edges=self._edge_count,
            scope=PlatformScope.ORGANIZATION.value,
        )

    def node_count(self) -> int:
        return self._entity_count

    def edge_count(self) -> int:
        return self._edge_count

    @property
    def scope(self) -> PlatformScope:
        return PlatformScope.ORGANIZATION

    @property
    def identity(self) -> str:
        return self._organization_id

    # ── Federation ────────────────────────────────────────────────────────

    @property
    def registry(self) -> RepositoryRegistry:
        """The repository registry owned by this organization memory."""
        return self._registry

    def register_repository(
        self,
        descriptor: RepositoryDescriptor,
    ) -> RepositoryDescriptor:
        """Register a repository with this organization's memory."""
        return self._registry.register(descriptor)

    def attach_memory(self, repo_id: str, memory: Any) -> None:
        """Attach a RepositoryMemory instance for federation."""
        self._repo_memories[repo_id] = memory
        self._entity_count += memory.node_count() if hasattr(memory, "node_count") else 0
        self._edge_count += memory.edge_count() if hasattr(memory, "edge_count") else 0

    def repository_memory(self, repo_id: str) -> Any | None:
        """Access a specific repository's memory (for query federation)."""
        return self._repo_memories.get(repo_id)

    def ingest_scan(self, repo_id: str, memory: Any) -> None:
        """Ingest scan results from a repository.

        Updates per-repo memory and organization-level indexes.
        """
        self._repo_memories[repo_id] = memory
        # Recompute organization-level counts
        self._entity_count = sum(
            m.node_count() if hasattr(m, "node_count") else 0
            for m in self._repo_memories.values()
        )
        self._edge_count = sum(
            m.edge_count() if hasattr(m, "edge_count") else 0
            for m in self._repo_memories.values()
        )