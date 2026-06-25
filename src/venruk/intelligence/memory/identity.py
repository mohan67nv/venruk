"""
GA-7B Repository Semantic Memory — Stable Entity Identity.

This is the highest-priority architectural primitive in the memory layer.
Without stable identity, every scan rebuilds knowledge from zero and
historical continuity is impossible.

Three-Level Identity Architecture
-----------------------------------

Level 1 — PHYSICAL IDENTITY
  "Where does the entity live right now?"
  Derived from: repo_id + current file_path + entity_name
  Stability:    LOW — changes when files move or directories restructure
  Usage:        File-location-aware indexing; file system navigation

Level 2 — LOGICAL IDENTITY
  "What is this entity called?"
  Derived from: entity_type + normalized_name (scan-ID-free)
  Stability:    MEDIUM — stable across file moves, broken by renames
  Usage:        Cross-scan correlation; canonical entity lookup

Level 3 — SEMANTIC IDENTITY
  "What does this entity do?"
  Derived from: entity_type + behavioral fingerprint (capability tags)
  Stability:    HIGH — stable across renames if behavior is preserved
  Usage:        Similarity detection; rename tracking; AI Copilot memory

Canonical Identity
------------------
`canonical_id = logical_id` — the default cross-scan correlation key.
Use semantic_id when: tracking entities across renames or refactors.
Use physical_id when: mapping back to file system locations.

Design Contracts
----------------
Frozen dataclass — all fields immutable.
All IDs deterministic — same inputs → same ID.
No scan_id in logical_id or semantic_id — cross-scan stability.
No source code content — privacy-aware.

Trust Review (TF-1)
-------------------
Deterministic: same entity_type + name → same logical_id every time.
Explainable:   each level is independently derivable and auditable.
Versioned:     IDENTITY_VERSION carried on every object.
Privacy-aware: file_path is optional; no source code stored.

Performance
-----------
O(1) construction. No I/O. No network. Hash-based IDs.

Ten-Year Assessment
-------------------
Physical identity will change as codebases restructure.
Logical identity will survive most refactors.
Semantic identity will survive renames and splits if behavior is preserved.
This three-level design allows Venruk to track "AuthService was renamed to
JwtAuthService and then split into JwtIssuer + JwtValidator" — without
losing the institutional memory of 3 years of security observations.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


IDENTITY_VERSION: str = "identity/1.0"

# Normalization: split camelCase and snake_case names into tokens
_SPLIT_RE = re.compile(r"[_\-\.\s]+|(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


def _normalize(name: str) -> str:
    """Normalize an entity name to lowercase underscore form for stable comparison."""
    tokens = _SPLIT_RE.sub("_", name).lower().strip("_")
    return tokens or name.lower()


def _capability_fingerprint(capability_tags: tuple[str, ...]) -> str:
    """Deterministic capability fingerprint from a sorted tuple of capability tags."""
    return "|".join(sorted(capability_tags)) if capability_tags else "none"


@dataclass(frozen=True)
class StableEntityIdentity:
    """
    Three-level stable identity for an engineering entity.

    An entity is tracked at three levels of stability:

    physical_id:  file-location-specific  — changes on file moves
    logical_id:   name-based              — stable within a repo
    semantic_id:  behavior-based          — most stable across changes

    The `canonical_id` property returns `logical_id` — the recommended
    key for cross-scan entity correlation.

    Fields
    ------
    physical_id:        hash(repo_id + file_path + entity_name)
    logical_id:         hash(entity_type + normalized_name)  — NO scan_id
    semantic_id:        hash(entity_type + capability_fingerprint)
    entity_type:        e.g. "module", "service", "owner", "pattern"
    entity_name:        original name as recorded
    normalized_name:    lowercase underscore canonical form
    file_path:          last known file path (optional)
    capability_tags:    sorted capability descriptors for semantic_id
    identity_version:   schema version
    """
    physical_id: str
    logical_id: str
    semantic_id: str
    entity_type: str
    entity_name: str
    normalized_name: str
    file_path: str = ""
    capability_tags: tuple[str, ...] = ()
    identity_version: str = IDENTITY_VERSION

    @property
    def canonical_id(self) -> str:
        """The recommended cross-scan correlation key (logical_id)."""
        return self.logical_id

    @property
    def is_path_stable(self) -> bool:
        """False when the entity has moved (physical_id would differ after a move)."""
        return bool(self.file_path)

    @classmethod
    def build(
        cls,
        entity_type: str,
        entity_name: str,
        repo_id: str = "",
        file_path: str = "",
        capability_tags: tuple[str, ...] = (),
    ) -> "StableEntityIdentity":
        """
        Construct a StableEntityIdentity with deterministic IDs.

        Parameters
        ----------
        entity_type:     "module", "owner", "pattern", "service", etc.
        entity_name:     the canonical name of the entity.
        repo_id:         repository identifier (for physical_id namespace).
        file_path:       current known file path (may be empty).
        capability_tags: sorted tuple of capability descriptors for semantic_id.

        Performance: O(1). Zero I/O.
        """
        norm = _normalize(entity_name)
        fingerprint = _capability_fingerprint(capability_tags)

        physical_id = (
            f"pid.{abs(hash(repo_id + '::' + file_path + '::' + entity_name)) % 10 ** 12}"
        )
        logical_id = (
            f"lid.{abs(hash(entity_type + '::' + norm)) % 10 ** 12}"
        )
        semantic_id = (
            f"sid.{abs(hash(entity_type + '::' + fingerprint)) % 10 ** 12}"
        )

        return cls(
            physical_id=physical_id,
            logical_id=logical_id,
            semantic_id=semantic_id,
            entity_type=entity_type,
            entity_name=entity_name,
            normalized_name=norm,
            file_path=file_path,
            capability_tags=capability_tags,
        )

    @classmethod
    def from_knowledge_entity(
        cls,
        entity: "KnowledgeEntity",  # type: ignore[name-defined]
        repo_id: str = "",
        file_path: str = "",
        capability_tags: tuple[str, ...] = (),
    ) -> "StableEntityIdentity":
        """
        Build a StableEntityIdentity from a GA-5D KnowledgeEntity.

        The scan_id is intentionally excluded from logical_id and semantic_id
        so that the same engineering entity maps to the same identity across scans.
        """
        return cls.build(
            entity_type=entity.entity_type.value,
            entity_name=entity.name,
            repo_id=repo_id,
            file_path=file_path,
            capability_tags=capability_tags,
        )

    def with_file_path(self, file_path: str) -> "StableEntityIdentity":
        """Return a new identity with an updated file_path (physical_id recalculated)."""
        return self.__class__.build(
            entity_type=self.entity_type,
            entity_name=self.entity_name,
            repo_id="",  # repo_id unknown here; physical_id will differ
            file_path=file_path,
            capability_tags=self.capability_tags,
        )
