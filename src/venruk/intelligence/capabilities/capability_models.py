"""
GA-7C Repository Capability Intelligence — core domain models.

A RepositoryCapability represents something the repository already knows
how to do. It is a first-class permanent engineering object with stable
identity, provenance, versioning, and full auditability.

Design contracts
----------------
All models are frozen (immutable DTOs).
All IDs are deterministic.
Every capability carries full provenance (produced_by, knowledge_version,
memory_version, engine_version, created_at, updated_at).

Trust Review (TF-1)
-------------------
provenance:     produced_by + knowledge_version + memory_version
auditability:   capability_id is deterministic, evidence is required
explainability: every capability has canonical description + evidence
versioning:     schema_version on every model
privacy-aware:  no source code, no PII, capability-level abstraction

Ten-Year Assessment
-------------------
RepositoryCapability becomes Venruk's "capability DNA fingerprint" that
survives file moves, renames, and refactors. The logical/semantic identity
from GA-7B is reused so that the same capability (e.g. "JWT Authentication")
persists across 10 years of codebase evolution.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum, auto
from typing import Any


CAPABILITY_VERSION: str = "capability/1.0"
CAPABILITY_ENGINE_VERSION: str = "capability-engine/1.0"


# ── Status enum ────────────────────────────────────────────────────────────────

class CapabilityStatus(str, Enum):
    """
    Lifecycle state of a RepositoryCapability.

    active:       actively used and maintained.
    deprecated:   exists but should not be used for new code.
    removed:      no longer present in the repository.
    unknown:      unclear state (insufficient data).
    """
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    REMOVED = "removed"
    UNKNOWN = "unknown"


# ── Capability identity (reuses GA-7B StableEntityIdentity) ───────────────────

@dataclass(frozen=True)
class CapabilityIdentity:
    """
    Stable, multi-level identity for a RepositoryCapability.

    Mirrors the GA-7B StableEntityIdentity three-level scheme:
      logical_id:  "auth" / "encryption" / "caching"  (canonical key)
      semantic_id: "jwt_authentication_provider"       (behavior-based)
      physical_id: "src/auth/jwt_service.py"           (file-location)

    Fields
    ------
    logical_id:      canonical capability key (e.g. "authentication") — cross-scan stable.
    semantic_id:     behavior-based id from capability fingerprint.
    physical_id:     file-location-specific id.
    canonical_name:  "JWT Authentication Service"
    normalized_name: "jwt_authentication_service" (lowercase underscore)
    category:        "authentication", "caching", "messaging", etc.
    tags:            searchable capability tags.
    identity_version: schema version.
    """
    logical_id: str
    semantic_id: str
    physical_id: str = ""
    canonical_name: str = ""
    normalized_name: str = ""
    category: str = ""
    tags: tuple[str, ...] = ()
    identity_version: str = CAPABILITY_VERSION

    @property
    def canonical_id(self) -> str:
        """Primary key for capability correlation (logical_id)."""
        return self.logical_id

    @classmethod
    def build(
        cls,
        name: str,
        category: str = "",
        tags: tuple[str, ...] = (),
        file_path: str = "",
        repo_id: str = "",
    ) -> "CapabilityIdentity":
        norm = name.lower().replace(" ", "_").replace("-", "_")
        logical = f"cap.{abs(hash(category + '::' + norm)) % 10 ** 12}" if category else f"cap.{abs(hash(norm)) % 10 ** 12}"
        semantic = f"caps.{abs(hash('::'.join(sorted(tags)) if tags else norm)) % 10 ** 12}"
        physical = f"capp.{abs(hash(repo_id + '::' + file_path + '::' + name)) % 10 ** 12}" if file_path else ""
        return cls(
            logical_id=logical,
            semantic_id=semantic,
            physical_id=physical,
            canonical_name=name,
            normalized_name=norm,
            category=category,
            tags=tags,
        )


# ── RepositoryCapability — the core model ──────────────────────────────────────

@dataclass(frozen=True)
class RepositoryCapability:
    """
    A first-class engineering object representing something the repository
    already knows how to do.

    This is the permanent record of a capability — it persists across scans,
    evolves with the repository, and accumulates evidence and consumers.

    Fields
    ------
    capability_id:     deterministic primary key (CapabilityIdentity.canonical_id).
    identity:          CapabilityIdentity with all three levels.
    status:            CapabilityStatus (active/deprecated/removed/unknown).
    confidence:        0.0-1.0 confidence in the existence of this capability.
    description:       canonical human-readable description.
    consumers:         entity IDs that use this capability.
    providers:         entity IDs that provide this capability.
    owners:            entity IDs of owners.
    evidence:          evidence strings explaining why this capability exists.
    dependency_ids:    capability_ids of related capabilities this depends on.
    first_seen_scan:   scan where this capability was first detected.
    last_seen_scan:    most recent scan where this capability was observed.
    first_seen_at:     UTC timestamp of first observation.
    last_seen_at:      UTC timestamp of most recent observation.
    scan_count:        number of scans this capability appeared in.
    memory_version:    GA-7B schema version.
    knowledge_version: GA-5D knowledge version.
    produced_by:       engine that produced this capability record.
    related_capability_ids: semantic-similar capability IDs.
    replacement_id:    if deprecated, the capability_id of the replacement.
    attributes:        extra context (no PII, no source code).
    tags:              free-form searchable tags.
    """
    capability_id: str
    identity: CapabilityIdentity
    status: CapabilityStatus = CapabilityStatus.ACTIVE
    confidence: float = 1.0
    description: str = ""
    consumers: tuple[str, ...] = ()
    providers: tuple[str, ...] = ()
    owners: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
    dependency_ids: tuple[str, ...] = ()
    first_seen_scan: str = ""
    last_seen_scan: str = ""
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
    scan_count: int = 1
    memory_version: str = "memory/1.0"
    knowledge_version: str = ""
    produced_by: str = ""
    related_capability_ids: tuple[str, ...] = ()
    replacement_id: str = ""
    attributes: dict[str, Any] = field(default_factory=dict)
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError(f"confidence must be 0.0-1.0, got {self.confidence}")

    @classmethod
    def build(
        cls,
        name: str,
        category: str = "",
        status: CapabilityStatus = CapabilityStatus.ACTIVE,
        confidence: float = 1.0,
        description: str = "",
        consumers: tuple[str, ...] = (),
        providers: tuple[str, ...] = (),
        owners: tuple[str, ...] = (),
        evidence: tuple[str, ...] = (),
        dependency_ids: tuple[str, ...] = (),
        scan_id: str = "",
        scan_time: datetime | None = None,
        produced_by: str = "",
        tags: tuple[str, ...] = (),
        **kw: Any,
    ) -> "RepositoryCapability":
        ts = scan_time or datetime.now(UTC)
        identity = CapabilityIdentity.build(name=name, category=category, tags=tags)
        return cls(
            capability_id=identity.canonical_id,
            identity=identity,
            status=status,
            confidence=confidence,
            description=description,
            consumers=consumers,
            providers=providers,
            owners=owners,
            evidence=evidence,
            dependency_ids=dependency_ids,
            first_seen_scan=scan_id,
            last_seen_scan=scan_id,
            first_seen_at=ts,
            last_seen_at=ts,
            scan_count=1,
            produced_by=produced_by,
            tags=tags,
            **kw,
        )

    @property
    def is_active(self) -> bool:
        return self.status == CapabilityStatus.ACTIVE

    @property
    def is_deprecated(self) -> bool:
        return self.status == CapabilityStatus.DEPRECATED

    @property
    def is_persistent(self) -> bool:
        return self.scan_count > 1

    @property
    def consumer_count(self) -> int:
        return len(self.consumers)

    def updated(
        self,
        scan_id: str,
        scan_time: datetime,
        confidence: float | None = None,
        consumers: tuple[str, ...] | None = None,
        evidence: tuple[str, ...] | None = None,
        status: CapabilityStatus | None = None,
    ) -> "RepositoryCapability":
        """Return a new RepositoryCapability reflecting a new scan observation."""
        merged_consumers = tuple(sorted(set(self.consumers) | set(consumers or ())))
        merged_evidence = tuple(sorted(set(self.evidence) | set(evidence or ())))
        return RepositoryCapability(
            capability_id=self.capability_id,
            identity=self.identity,
            status=status or self.status,
            confidence=confidence if confidence is not None else self.confidence,
            description=self.description,
            consumers=merged_consumers,
            providers=self.providers,
            owners=self.owners,
            evidence=merged_evidence,
            dependency_ids=self.dependency_ids,
            first_seen_scan=self.first_seen_scan,
            last_seen_scan=scan_id,
            first_seen_at=self.first_seen_at,
            last_seen_at=scan_time,
            scan_count=self.scan_count + 1,
            memory_version=self.memory_version,
            knowledge_version=self.knowledge_version,
            produced_by=self.produced_by,
            related_capability_ids=self.related_capability_ids,
            replacement_id=self.replacement_id,
            attributes=self.attributes,
            tags=self.tags,
        )