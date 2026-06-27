"""GA-8A.1 OrganizationMemory — canonical federated memory layer (stabilized).

Implements MemoryProvider. Coordinates RepositoryMemory instances for the
entire organization. FEDERATION, not centralization.

Design principles
-----------------
  - Owns:     organization-level indexes and metadata
  - Delegates: entity/graph queries → per-repo RepositoryMemory
  - Never:    duplicates repository graphs or intelligence

This is the SINGLE canonical OrganizationMemory implementation.
GA-7.3 skeleton (fabric/__init__.py) re-exports from here.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.platform import (
    PlatformResult,
    PlatformScope,
    PlatformVersion,
    PlatformProvenance,
    platform_version_for,
    generate_id,
)
from venruk.fabric import (
    MemoryProvider,
    OrganizationMemoryConfig,
    OrganizationMemorySummary,
)
from venruk.fabric.registry import RepositoryRegistry
from venruk.fabric.descriptor import RepositoryDescriptor, RepositoryStatus


class OrganizationMemory(MemoryProvider):
    """Federated memory across all repositories in an organization.

    Implements MemoryProvider so that cross-repo consumers can treat
    OrganizationMemory identically to RepositoryMemory.

    Architecture
    ------------
    OrganizationMemory owns:
      - RepositoryRegistry (descriptor lifecycle)
      - Per-repo memory references (for federation)
      - Organization-level counters

    OrganizationMemory delegates to:
      - RepositoryMemory instances for entity/graph queries

    OrganizationMemory never:
      - Copies repository graphs
      - Maintains parallel entity data
      - Performs repository traversal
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
        # Per-repo memories — lazy-loaded, never duplicated
        self._repo_memories: dict[str, Any] = {}
        # Cached counts — recomputed on ingest_scan()
        self._entity_count: int = 0
        self._edge_count: int = 0
        self._scans_merged: int = 0

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def organization_id(self) -> str:
        return self._organization_id

    @property
    def scope(self) -> PlatformScope:
        return PlatformScope.ORGANIZATION

    @property
    def identity(self) -> str:
        return self._organization_id

    @property
    def registry(self) -> RepositoryRegistry:
        """Registry owned by this organization memory."""
        return self._registry

    # ── MemoryProvider interface ──────────────────────────────────────────────

    def entity(self, entity_id: str) -> Any | None:
        """Look up entity across all registered repos. First match wins."""
        for mem in self._repo_memories.values():
            e = mem.entity(entity_id)
            if e is not None:
                return e
        return None

    def all_entities(self) -> tuple[Any, ...]:
        """All entities federated across all repos."""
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
        stats = self._registry.statistics()
        return OrganizationMemorySummary(
            organization_id=self._organization_id,
            total_repositories=stats["total_repos"],
            total_entities=self._entity_count,
            total_edges=self._edge_count,
            total_scans_merged=self._scans_merged,
            scope=PlatformScope.ORGANIZATION.value,
        )

    def node_count(self) -> int:
        return self._entity_count

    def edge_count(self) -> int:
        return self._edge_count

    # ── Repository management ─────────────────────────────────────────────────

    def register_repository(self, descriptor_or_id: "Any", memory: "Any | None" = None) -> "Any":
        """Register a repository with this organization memory.

        Accepts either:
          - register_repository(descriptor: RepositoryDescriptor)
          - register_repository(repo_id: str, memory: RepositoryMemory)

        The second form is provided for backward compatibility. Prefer
        the first form in new code — pass a RepositoryDescriptor.
        """
        from venruk.fabric.descriptor import RepositoryDescriptor as _RD
        if isinstance(descriptor_or_id, _RD):
            result = self._registry.register(descriptor_or_id)
            if memory is not None:
                self._repo_memories[descriptor_or_id.repo_id] = memory
                self._recompute_counts()
            return result
        else:
            # Backward compat: (repo_id: str, memory: Any)
            repo_id = descriptor_or_id
            if memory is not None:
                self._repo_memories[repo_id] = memory
                self._recompute_counts()
            return repo_id

    def deregister_repository(self, repo_id: str) -> None:
        """Remove a repository from organization memory."""
        self._registry.remove(repo_id)
        removed_mem = self._repo_memories.pop(repo_id, None)
        if removed_mem is not None:
            # Recompute counts without the removed repo
            self._recompute_counts()

    def attach_memory(self, repo_id: str, memory: Any) -> None:
        """Attach a RepositoryMemory for federation. Does not copy data."""
        self._repo_memories[repo_id] = memory
        self._recompute_counts()

    def ingest_scan(self, repo_id: str, memory: Any) -> None:
        """Ingest scan results from a repository.

        Updates per-repo memory reference and recomputes org-level counts.
        The scan result is NOT duplicated — only referenced.
        """
        self._repo_memories[repo_id] = memory
        self._scans_merged += 1
        self._recompute_counts()

    def repository_memory(self, repo_id: str) -> Any | None:
        """Access a specific repository's memory (for query delegation)."""
        return self._repo_memories.get(repo_id)

    def repository_memories(self) -> dict[str, Any]:
        """All per-repo memory instances (for federation utilities)."""
        return dict(self._repo_memories)

    def repository_ids(self) -> tuple[str, ...]:
        """IDs of repositories with attached memory."""
        return tuple(self._repo_memories.keys())

    # ── Internal ──────────────────────────────────────────────────────────────

    def _recompute_counts(self) -> None:
        """Recompute organization-level entity/edge counts from all repos."""
        self._entity_count = 0
        self._edge_count = 0
        for mem in self._repo_memories.values():
            try:
                self._entity_count += mem.graph.node_count
                self._edge_count += mem.graph.edge_count
            except Exception:
                pass