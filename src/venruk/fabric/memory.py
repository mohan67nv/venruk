"""GA-8A — OrganizationMemory.

Federated memory layer coordinating RepositoryMemory instances.
Implements MemoryProvider. Federation, NOT centralization.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.platform import PlatformScope, PlatformResult
from venruk.fabric import MemoryProvider


@dataclass(frozen=True)
class OrganizationMemorySummary(PlatformResult):
    """Fleet-level memory summary — dashboard view across repos."""
    organization_id: str = ""
    total_repositories: int = 0
    total_entities: int = 0
    total_edges: int = 0
    total_scans_merged: int = 0
    scope: str = PlatformScope.ORGANIZATION.value

    @property
    def is_empty(self) -> bool:
        return self.total_repositories == 0


class OrganizationMemory(MemoryProvider):
    """Federated memory across all repositories in an organization.

    Coordinates per-repo RepositoryMemory instances. Does NOT duplicate
    repository intelligence. Each repository remains autonomous.
    OrganizationMemory is a federation layer that routes queries and
    aggregates results.

    Implements MemoryProvider so GA-8B engines can consume it through
    the same interface as RepositoryMemory.
    """

    def __init__(self, organization_id: str) -> None:
        self._org_id = organization_id
        self._repo_memories: dict[str, Any] = {}

    # ── MemoryProvider interface ─────────────────────────────────────────

    @property
    def scope(self) -> PlatformScope:
        return PlatformScope.ORGANIZATION

    @property
    def identity(self) -> str:
        return self._org_id

    # ── Repository registration ─────────────────────────────────────────

    def register_repository(self, repo_id: str, memory: Any) -> None:
        """Register a RepositoryMemory under this organization."""
        self._repo_memories[repo_id] = memory

    def deregister_repository(self, repo_id: str) -> None:
        self._repo_memories.pop(repo_id, None)

    # ── Federated queries ────────────────────────────────────────────────

    def entity(self, entity_id: str) -> Any | None:
        """Look up entity across all registered repos. Returns first match."""
        for mem in self._repo_memories.values():
            result = mem.entity(entity_id)
            if result is not None:
                return result
        return None

    def all_entities(self) -> tuple[Any, ...]:
        """All entities across all repos (federated)."""
        results = []
        for mem in self._repo_memories.values():
            results.extend(mem.all_entities())
        return tuple(results)

    def entity_history(self, entity_id: str) -> tuple[Any, ...]:
        for mem in self._repo_memories.values():
            history = mem.entity_history(entity_id)
            if history:
                return history
        return ()

    def summary(self) -> OrganizationMemorySummary:
        return OrganizationMemorySummary(
            organization_id=self._org_id,
            total_repositories=len(self._repo_memories),
            total_entities=self.node_count(),
            total_edges=self.edge_count(),
        )

    def node_count(self) -> int:
        total = 0
        for mem in self._repo_memories.values():
            try:
                total += mem.graph.node_count
            except Exception:
                pass
        return total

    def edge_count(self) -> int:
        total = 0
        for mem in self._repo_memories.values():
            try:
                total += mem.graph.edge_count
            except Exception:
                pass
        return total

    # ── Organization-specific ────────────────────────────────────────────

    def repository_memories(self) -> dict[str, Any]:
        """Access underlying per-repo memories."""
        return dict(self._repo_memories)

    def repository_ids(self) -> tuple[str, ...]:
        return tuple(self._repo_memories.keys())