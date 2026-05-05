"""GA-7.3 — Generation 2 Architecture Skeleton.

MemoryProvider abstraction, OrganizationMemory interface, and
EngineeringIntelligenceFabric contract. NO business logic.
These are pure architectural contracts that GA-8 will implement.

Platform Core v1 is FROZEN. This skeleton extends it additively.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from venruk.platform import (
    PlatformScope,
    PlatformVersion,
    PlatformProvenance,
    PlatformResult,
    PlatformMetrics,
    PlatformDiagnostics,
    generate_id,
)


# ══════════════════════════════════════════════════════════════════════════════
# MemoryProvider — abstraction shared by RepositoryMemory and OrganizationMemory
# ══════════════════════════════════════════════════════════════════════════════

class MemoryProvider(ABC):
    """Abstract interface for memory providers at any scope level.

    Generation 1:  RepositoryMemory (per-repo).
    Generation 2:  OrganizationMemory (fleet-level).
    Generation 3+: EnterpriseMemory, GlobalMemory.

    All implementations must be append-only and support deterministic replay.
    """

    @abstractmethod
    def entity(self, entity_id: str) -> Any | None: ...

    @abstractmethod
    def all_entities(self) -> tuple[Any, ...]: ...

    @abstractmethod
    def entity_history(self, entity_id: str) -> tuple[Any, ...]: ...

    @abstractmethod
    def summary(self) -> Any: ...

    @abstractmethod
    def node_count(self) -> int: ...

    @abstractmethod
    def edge_count(self) -> int: ...

    @property
    @abstractmethod
    def scope(self) -> PlatformScope: ...

    @property
    @abstractmethod
    def identity(self) -> str: ...


# ══════════════════════════════════════════════════════════════════════════════
# OrganizationMemory — fleet-level memory (GA-8 skeleton)
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class OrganizationMemoryConfig:
    """Configuration for OrganizationMemory. GA-8 implements."""
    organization_id: str = ""
    repository_ids: tuple[str, ...] = ()
    scope: str = PlatformScope.ORGANIZATION.value
    federation_strategy: str = "lazy"
    max_concurrent: int = 10


@dataclass(frozen=True)
class OrganizationMemorySummary(PlatformResult):
    """Fleet-level memory summary — dashboard view across repos."""
    organization_id: str = ""
    total_repositories: int = 0
    total_entities: int = 0
    total_edges: int = 0
    total_scans_merged: int = 0
    repository_ids: tuple[str, ...] = ()
    scope: str = PlatformScope.ORGANIZATION.value

    @property
    def is_empty(self) -> bool:
        return self.total_repositories == 0


# ══════════════════════════════════════════════════════════════════════════════
# OrganizationIdentity — globally unique identity across repos
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class OrganizationIdentity(PlatformResult):
    """Globally unique identity within an organization scope."""
    canonical_id: str = ""
    repository_ids: tuple[str, ...] = ()
    primary_repo: str = ""
    scope: str = PlatformScope.ORGANIZATION.value
    entity_type: str = ""
    entity_name: str = ""

    @classmethod
    def build(
        cls,
        entity_type: str,
        entity_name: str,
        repository_ids: tuple[str, ...] = (),
        primary_repo: str = "",
        scope: str = PlatformScope.ORGANIZATION.value,
    ) -> "OrganizationIdentity":
        return cls(
            identity=generate_id("oid", entity_type, entity_name, scope=scope),
            canonical_id=generate_id("oid", entity_type, entity_name, scope=scope),
            repository_ids=repository_ids,
            primary_repo=primary_repo or (repository_ids[0] if repository_ids else ""),
            scope=scope,
            entity_type=entity_type,
            entity_name=entity_name,
        )


# ══════════════════════════════════════════════════════════════════════════════
# CrossRepositoryQuery — query across multiple repos (GA-8 skeleton)
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class CrossRepositoryQuery(PlatformResult):
    """Query spanning multiple repositories. GA-8 implements federation."""
    query_id: str = ""
    query_type: str = ""
    target_id: str = ""
    repository_ids: tuple[str, ...] = ()
    results: tuple[Any, ...] = ()
    federated_at: Any = None
    scope: str = PlatformScope.ORGANIZATION.value


# ══════════════════════════════════════════════════════════════════════════════
# EngineeringIntelligenceFabric — GA-8 coordinator skeleton
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class FabricConfig:
    """Configuration for the Engineering Intelligence Fabric."""
    organization_id: str = ""
    repository_ids: tuple[str, ...] = ()
    scope: str = PlatformScope.ORGANIZATION.value
    memory_provider: str = "organization"


class EngineeringIntelligenceFabric:
    """Organization-scale intelligence coordinator (GA-8 skeleton).

    The Fabric is to GA-8 what EngineeringIntelligencePlatform was to GA-7:
    the single entry point for organization-scale consumers.

    GA-8 implementation responsibilities:
      - Manage fleet of EngineeringIntelligencePlatform instances
      - Federate queries across repositories
      - Aggregate cross-repo results
      - Maintain organization-level audit trail and provenance
    """

    def __init__(self, config: FabricConfig | None = None) -> None:
        self._config = config or FabricConfig()

    @property
    def scope(self) -> PlatformScope:
        return PlatformScope(self._config.scope)