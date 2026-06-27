"""GA-8B — KnowledgeFederationEngine.

Deterministic federation of knowledge from multiple RepositoryMemory instances.
NO AI. NO ML. NO embeddings. Pure deterministic identity resolution.

Architecture principles enforced:
  - RepositoryMemory is authoritative — never modified or duplicated
  - Federation produces a VIEW, not a copy
  - Identity resolution uses entity_type + entity_name (canonical attributes)
  - Conflict detection is deterministic: same name, different type = conflict
  - All outputs carry complete provenance back to source repositories

Algorithm
---------
1. Collect entities from all active RepositoryMemory instances
2. Group by (entity_type, entity_name) — the canonical identity key
3. For each group: build OrganizationEntity with all KnowledgeSources
4. Detect conflicts: same name, incompatible types = KnowledgeConflict
5. Return KnowledgeFederationResult
"""
from __future__ import annotations

from typing import Any

from venruk.fabric.knowledge import (
    KnowledgeConflict,
    KnowledgeFederationResult,
    KnowledgeSource,
    OrganizationEntity,
    OrganizationKnowledgeSnapshot,
    ConflictType,
)


class KnowledgeFederationEngine:
    """Deterministic knowledge federation across repositories.

    Usage
    -----
    engine = KnowledgeFederationEngine()
    result = engine.federate(org_memory, organization_id="acme")
    for entity in result.shared_entities:
        print(f"{entity.entity_name}: {entity.repository_count} repos")

    Stateless: every call produces a fresh result from current repo state.
    """

    def federate(
        self,
        repo_memories: dict[str, Any],
        organization_id: str = "",
        entity_types: tuple[str, ...] = (),
    ) -> KnowledgeFederationResult:
        """Federate knowledge from all repository memories.

        Parameters
        ----------
        repo_memories:  dict of {repo_id: RepositoryMemory}
        organization_id: org identifier for ID scoping
        entity_types:   optional filter; empty = include all types

        Returns
        -------
        KnowledgeFederationResult with federated entities and conflicts.
        """
        # Step 1: Collect all entities with source attribution
        entity_map: dict[tuple[str, str], list[KnowledgeSource]] = {}
        for repo_id, memory in repo_memories.items():
            try:
                nodes = memory.all_entities()
            except Exception:
                continue
            for node in nodes:
                etype = getattr(node, "entity_type", "")
                ename = getattr(node, "entity_name", "")
                if not etype or not ename:
                    continue
                if entity_types and etype not in entity_types:
                    continue
                key = (etype, ename)
                source = KnowledgeSource(
                    repo_id=repo_id,
                    entity_id=getattr(node, "node_id", ""),
                    confidence=getattr(node, "confidence", 1.0),
                    scan_id=getattr(node, "last_seen_scan", ""),
                    last_seen_at=getattr(node, "last_seen_at", None),
                    capability_tags=tuple(getattr(node, "capability_tags", ()) or ()),
                    knowledge_version=getattr(node, "knowledge_version", ""),
                )
                entity_map.setdefault(key, []).append(source)

        # Step 2: Build OrganizationEntity objects
        org_entities: list[OrganizationEntity] = []
        for (etype, ename), sources in entity_map.items():
            org_entities.append(
                OrganizationEntity.build(
                    entity_name=ename,
                    entity_type=etype,
                    sources=tuple(sources),
                    org_id=organization_id,
                )
            )

        # Step 3: Detect conflicts
        conflicts = self.detect_conflicts(entity_map, organization_id)

        return KnowledgeFederationResult.build(
            entities=tuple(org_entities),
            conflicts=tuple(conflicts),
            sources_count=len(repo_memories),
            organization_id=organization_id,
        )

    def resolve_identity(
        self,
        entity_name: str,
        entity_type: str,
        repo_memories: dict[str, Any],
    ) -> tuple[KnowledgeSource, ...]:
        """Find all sources for a given (entity_type, entity_name) across repos.

        Returns the KnowledgeSource from each repository that contains
        this entity. Empty tuple if not found anywhere.
        """
        sources: list[KnowledgeSource] = []
        for repo_id, memory in repo_memories.items():
            try:
                nodes = memory.all_entities()
            except Exception:
                continue
            for node in nodes:
                if (getattr(node, "entity_type", "") == entity_type and
                        getattr(node, "entity_name", "") == entity_name):
                    sources.append(
                        KnowledgeSource(
                            repo_id=repo_id,
                            entity_id=getattr(node, "node_id", ""),
                            confidence=getattr(node, "confidence", 1.0),
                            scan_id=getattr(node, "last_seen_scan", ""),
                            last_seen_at=getattr(node, "last_seen_at", None),
                            capability_tags=tuple(getattr(node, "capability_tags", ()) or ()),
                            knowledge_version=getattr(node, "knowledge_version", ""),
                        )
                    )
        return tuple(sources)

    def detect_conflicts(
        self,
        entity_map: dict[tuple[str, str], list[KnowledgeSource]],
        organization_id: str = "",
    ) -> list[KnowledgeConflict]:
        """Detect conflicts from the federated entity map.

        Conflict detection rules (deterministic):
        1. Same name, different types → SAME_NAME_DIFFERENT_TYPE
        2. Same name+type, 3+ repos → DUPLICATE (potential)
        """
        conflicts: list[KnowledgeConflict] = []

        # Group by name only to find same-name, different-type conflicts
        by_name: dict[str, list[tuple[str, str, list[KnowledgeSource]]]] = {}
        for (etype, ename), sources in entity_map.items():
            by_name.setdefault(ename, []).append((etype, ename, sources))

        for ename, entries in by_name.items():
            if len(entries) > 1:
                # Multiple types with the same name
                types = list({e[0] for e in entries})
                all_sources = tuple(s for e in entries for s in e[2])
                conflicts.append(
                    KnowledgeConflict.build(
                        entity_name=ename,
                        entity_type=types[0],  # primary type
                        conflict_type=ConflictType.SAME_NAME_DIFFERENT_TYPE,
                        sources=all_sources,
                        description=(
                            f"'{ename}' has conflicting types: "
                            f"{', '.join(types)} across {len(all_sources)} sources"
                        ),
                    )
                )

            # Duplicate detection: same name+type in 3+ repos
            for etype, ename2, sources in entries:
                repo_count = len({s.repo_id for s in sources})
                if repo_count >= 3:
                    conflicts.append(
                        KnowledgeConflict.build(
                            entity_name=ename2,
                            entity_type=etype,
                            conflict_type=ConflictType.DUPLICATE,
                            sources=tuple(sources),
                            description=(
                                f"'{ename2}' ({etype}) exists in {repo_count} repositories. "
                                "Consider consolidating into a shared service."
                            ),
                        )
                    )

        return conflicts

    def snapshot(
        self,
        repo_memories: dict[str, Any],
        organization_id: str = "",
    ) -> OrganizationKnowledgeSnapshot:
        """Build a point-in-time snapshot of organization knowledge."""
        result = self.federate(repo_memories, organization_id)
        return OrganizationKnowledgeSnapshot.build(
            organization_id=organization_id,
            federation_result=result,
            repo_ids=tuple(sorted(repo_memories.keys())),
        )