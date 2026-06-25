"""
GA-7B RepositoryMemory — the permanent institutional memory layer.

This is the top-level object in the GA-7B memory layer.
It is the API boundary for all consumers of persistent engineering knowledge.

Architecture
------------
RepositoryMemory orchestrates:
  PersistentSemanticGraph  — append-only node/edge store with provenance
  SemanticIndex            — deterministic multi-dimensional lookup
  SimilarityEngine         — structural similarity (no ML)
  KnowledgeReuseEngine     — reuse detection (foundation for AI Churn Prevention)
  MemoryStore              — storage backend (InMemory by default)

Data flow
---------
  EngineeringKnowledgeContext (GA-5D)
  RepositoryDNA              (GA-5C)          ─► merge_scan()
  ReasoningResult            (GA-6A)                  │
  CorrelationResult          (GA-6B)                  ▼
                                            PersistentSemanticGraph
                                                    │
                                             SemanticIndex
                                                    │
                                         entity() / entity_history()
                                         similar_entities()
                                         knowledge_reuse()
                                         repository_capabilities()
                                         persistent_patterns()
                                         summary()

Append-only invariant
---------------------
Historical knowledge is NEVER deleted.
Every merge_scan() call adds new nodes/edges/entries.
Entities are updated by creating a new version (last_seen updated),
not by mutating the existing node.

Platform invariants preserved
------------------------------
  ✓ Zero repository traversal
  ✓ Zero AST parsing / filesystem I/O during analysis
  ✓ Zero duplicate graph construction (consumes existing intelligence)
  ✓ Immutable outputs from all query methods
  ✓ O(N) construction per merge_scan()
  ✓ Deterministic behavior (same inputs → same state)

Trust Review (TF-1)
-------------------
Every entity in memory carries:
  - first_seen_scan / last_seen_scan (temporal provenance)
  - knowledge_version (schema version)
  - graph_version (GA-7B schema version)
  - confidence (0.0-1.0, auditable)
  - capability_tags (explainable capabilities)
  - scan_count (persistence evidence)

GDPR / DPDP compliance
-----------------------
The MemoryStore.delete(repo_id) method provides Right-to-Erasure.
No PII is stored in MemoryNode attributes by design.
File paths are stored in StableEntityIdentity.file_path but
they are considered operational metadata, not personal data.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic
from typing import Any

from venruk.intelligence.memory.graph import PersistentSemanticGraph
from venruk.intelligence.memory.identity import StableEntityIdentity
from venruk.intelligence.memory.index import SemanticIndex
from venruk.intelligence.memory.models import (
    MEMORY_VERSION,
    MemoryMergeResult,
    MemoryNode,
    MemoryState,
)
from venruk.intelligence.memory.reuse import KnowledgeReuseEngine, ReuseCandidate
from venruk.intelligence.memory.similarity import SimilarityEngine, SimilarityResult
from venruk.intelligence.memory.store import InMemoryStore, MemoryStore


# ── Summary model ──────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RepositoryMemorySummary:
    """
    High-level summary of a RepositoryMemory instance.

    Intended for dashboards, CLI output, and PR integrations.

    Fields
    ------
    repo_id:                  repository identifier.
    total_entities:           unique engineering entities tracked.
    total_edges:              total relationship observations.
    scans_merged:             number of scans merged into this memory.
    oldest_scan:              first scan_id ever merged.
    latest_scan:              most recent scan_id merged.
    capabilities_detected:    all unique capability tags across entities.
    persistent_patterns:      capability tags seen in 2+ scans.
    persistent_entity_count:  entities seen in more than one scan.
    memory_version:           schema version.
    produced_at:              UTC timestamp of this summary.
    """
    repo_id: str
    total_entities: int = 0
    total_edges: int = 0
    scans_merged: int = 0
    oldest_scan: str = ""
    latest_scan: str = ""
    capabilities_detected: tuple[str, ...] = ()
    persistent_patterns: tuple[str, ...] = ()
    persistent_entity_count: int = 0
    memory_version: str = MEMORY_VERSION
    produced_at: datetime | None = None

    @property
    def is_empty(self) -> bool:
        return self.total_entities == 0

    @property
    def has_persistent_knowledge(self) -> bool:
        return self.persistent_entity_count > 0


# ── Main API ───────────────────────────────────────────────────────────────────

class RepositoryMemory:
    """
    Permanent institutional memory for a single repository.

    This is the primary consumer-facing API for GA-7B.
    All intelligence engines (GA-5/GA-6/GA-7A) feed into this via merge_scan().
    All downstream consumers (AI Copilot, Dashboard, CLI) read from this.

    Thread safety: NOT thread-safe.  External synchronization required.

    Usage
    -----
    ::

        memory = RepositoryMemory("repo-123")
        result = memory.merge_scan(
            scan_id="scan-abc",
            knowledge_context=ekc,
            dna=dna,
            reasoning_result=reasoning,
        )
        node = memory.entity("lid.123456789")
        history = memory.entity_history("lid.123456789")
        candidates = memory.knowledge_reuse("jwt authentication")
        similar = memory.similar_entities("lid.123456789")
        summary = memory.summary()
    """

    def __init__(
        self,
        repo_id: str,
        store: MemoryStore | None = None,
    ) -> None:
        self._repo_id = repo_id
        self._store = store if store is not None else InMemoryStore()
        self._graph = PersistentSemanticGraph()
        self._index = SemanticIndex()
        self._similarity = SimilarityEngine()
        self._reuse = KnowledgeReuseEngine()
        self._created_at: datetime | None = None
        self._updated_at: datetime | None = None
        # Try to restore from store
        self._restore_from_store()

    @property
    def graph(self) -> "PersistentSemanticGraph":
        """
        Public accessor for the persistent semantic graph.

        Consumers that need graph traversal (e.g., ImpactEngine,
        dependency_chain) should use this property rather than
        accessing ``_graph`` directly.

        Returns
        -------
        PersistentSemanticGraph — the append-only, provenance-aware
        graph backing this RepositoryMemory instance.
        """
        return self._graph

    # ── Core write API: merge_scan ─────────────────────────────────────────────

    def merge_scan(
        self,
        scan_id: str,
        knowledge_context: Any = None,
        dna: Any = None,
        reasoning_result: Any = None,
        correlation_result: Any = None,
        scan_time: datetime | None = None,
        repo_id: str | None = None,
    ) -> MemoryMergeResult:
        """
        Merge intelligence from a new scan into persistent memory.

        This is the append-only write path.  All existing nodes/edges are
        preserved.  New entities are added; existing entities are updated
        with new last_seen timestamps and merged capability tags.

        Parameters
        ----------
        scan_id:           unique identifier for this scan.
        knowledge_context: EngineeringKnowledgeContext from GA-5D (optional).
        dna:               RepositoryDNA from GA-5C (optional).
        reasoning_result:  ReasoningResult from GA-6A (optional).
        correlation_result: CorrelationResult from GA-6B (optional).
        scan_time:         UTC timestamp of the scan (defaults to now()).
        repo_id:           override for repository ID.

        Returns
        -------
        MemoryMergeResult with counts and performance metrics.

        Performance: O(N) where N = entity count in knowledge_context.
        """
        t0 = monotonic()
        ts = scan_time or datetime.now(UTC)
        effective_repo_id = repo_id or self._repo_id
        nodes_added = 0
        nodes_updated = 0
        edges_added = 0
        entries_added = 0
        warnings: list[str] = []

        if self._created_at is None:
            self._created_at = ts
        self._updated_at = ts

        # Register this scan in the graph
        self._graph.register_scan(scan_id)

        # ── Ingest KnowledgeContext entities ──────────────────────────────────
        if knowledge_context is not None:
            try:
                entities = list(getattr(knowledge_context, "entities", {}).values())
            except Exception:
                entities = []
                warnings.append("knowledge_context.entities not iterable.")

            kv = getattr(knowledge_context, "knowledge_version", "")
            for entity in entities:
                try:
                    cap_tags = self._entity_to_capability_tags(entity)
                    identity = StableEntityIdentity.from_knowledge_entity(
                        entity, repo_id=effective_repo_id, capability_tags=cap_tags
                    )
                    existing = self._graph.node(identity.canonical_id)
                    node = self._graph.add_node(
                        identity=identity,
                        scan_id=scan_id,
                        scan_time=ts,
                        confidence=getattr(entity, "confidence", 1.0),
                        knowledge_version=kv,
                        capability_tags=cap_tags,
                        observation_ids=self._entity_observation_ids(entity),
                    )
                    self._index.add_node(node)
                    if existing is None:
                        nodes_added += 1
                    else:
                        nodes_updated += 1
                    entries_added += 1
                except Exception as exc:
                    warnings.append(f"Entity ingest failed: {exc}")

            # ── Ingest KnowledgeContext relationships ─────────────────────────
            try:
                rels = list(getattr(knowledge_context, "relationships", {}).values())
            except Exception:
                rels = []

            for rel in rels:
                try:
                    src = getattr(rel, "source_id", "")
                    tgt = getattr(rel, "target_id", "")
                    rel_type = str(getattr(getattr(rel, "relationship_type", ""), "value", rel.relationship_type))
                    edge = self._graph.add_edge(
                        source_node_id=self._resolve_node_id(src),
                        target_node_id=self._resolve_node_id(tgt),
                        relationship_type=rel_type,
                        scan_id=scan_id,
                        produced_by="knowledge_engine",
                        confidence=getattr(rel, "confidence", 1.0),
                        scan_time=ts,
                    )
                    edges_added += 1
                except Exception as exc:
                    warnings.append(f"Relationship ingest failed: {exc}")

        # ── Ingest DNA characteristics as capability tags ──────────────────────
        if dna is not None:
            try:
                self._ingest_dna(dna, scan_id, ts)
            except Exception as exc:
                warnings.append(f"DNA ingest failed: {exc}")

        # ── Ingest ReasoningResult decisions ──────────────────────────────────
        if reasoning_result is not None:
            try:
                self._ingest_reasoning(reasoning_result, scan_id, ts)
            except Exception as exc:
                warnings.append(f"Reasoning ingest failed: {exc}")

        # ── Ingest CorrelationResult initiatives ──────────────────────────────
        if correlation_result is not None:
            try:
                self._ingest_correlation(correlation_result, scan_id, ts)
            except Exception as exc:
                warnings.append(f"Correlation ingest failed: {exc}")

        # ── Persist state ─────────────────────────────────────────────────────
        try:
            state = self._build_state()
            self._store.save_state(state)
        except Exception as exc:
            warnings.append(f"State persist failed: {exc}")

        elapsed_ms = (monotonic() - t0) * 1000

        return MemoryMergeResult(
            scan_id=scan_id,
            nodes_added=nodes_added,
            nodes_updated=nodes_updated,
            edges_added=edges_added,
            entries_added=entries_added,
            merge_time_ms=round(elapsed_ms, 2),
            warnings=tuple(warnings),
        )

    # ── Core read API ─────────────────────────────────────────────────────────

    def entity(self, entity_id: str) -> MemoryNode | None:
        """
        Look up a MemoryNode by its canonical_id (logical_id).

        O(1) dict lookup.
        Returns None if no entity with this ID exists.
        """
        return self._index.by_id(entity_id)

    def entity_by_logical_id(self, logical_id: str) -> MemoryNode | None:
        """Look up by explicit logical_id. O(1)."""
        return self._index.by_logical_id(logical_id)

    def entity_history(self, entity_id: str) -> tuple[Any, ...]:
        """
        Return all MemoryEntry timeline records for an entity.

        Timeline is ordered by insertion (chronological by scan).
        O(E) where E = total entry count.
        """
        return self._graph.entries_for_node(entity_id)

    def entity_timeline(self, entity_id: str) -> tuple[Any, ...]:
        """Alias for entity_history — explicit timeline semantics."""
        return self.entity_history(entity_id)

    def similar_entities(
        self,
        entity_id: str,
        top_n: int = 10,
        min_score: float = 0.2,
    ) -> tuple[SimilarityResult, ...]:
        """
        Find entities similar to the one identified by entity_id.

        Uses deterministic structural similarity (no ML, no embeddings).
        O(N) where N = total entity count.
        """
        query = self._index.by_id(entity_id)
        if query is None:
            return ()
        all_nodes = self._index.all_nodes()
        return self._similarity.similar_entities(query, all_nodes, top_n=top_n, min_score=min_score)

    def knowledge_reuse(
        self,
        query: str,
        top_n: int = 10,
        min_score: float = 0.1,
    ) -> tuple[ReuseCandidate, ...]:
        """
        Search for existing entities that could satisfy a new capability need.

        Returns ReuseCandidate objects ordered by relevance.
        O(N) over all indexed nodes.
        """
        return self._reuse.knowledge_reuse(query, self._index, top_n=top_n, min_score=min_score)

    def repository_capabilities(self) -> tuple[str, ...]:
        """
        Return all unique capability tags known across all entities.

        Ordered alphabetically.
        """
        return self._index.all_capability_tags()

    def persistent_patterns(self) -> tuple[str, ...]:
        """
        Return capability tags that appear on entities seen in more than one scan.

        These are the most reliably-detected capabilities in this repository.
        """
        seen: set[str] = set()
        for node in self._index.all_nodes():
            if node.is_persistent:
                seen.update(
                    tag for tag in node.capability_tags
                    if not tag.lower().startswith(("owner:", "arch:", "decision:"))
                )
        return tuple(sorted(seen))

    def entities_by_type(self, entity_type: str) -> tuple[MemoryNode, ...]:
        return self._index.by_type(entity_type)

    def entities_by_owner(self, owner: str) -> tuple[MemoryNode, ...]:
        return self._index.by_owner(owner)

    def entities_by_capability(self, capability: str) -> tuple[MemoryNode, ...]:
        return self._index.by_capability(capability)

    def all_entities(self) -> tuple[MemoryNode, ...]:
        return self._index.all_nodes()

    def repository_memory_summary(self) -> RepositoryMemorySummary:
        """Alias for summary() — explicit memory semantics."""
        return self.summary()

    def summary(self) -> RepositoryMemorySummary:
        """
        Produce an immutable high-level summary of this RepositoryMemory.

        O(N) to compute persistent entity count.
        """
        all_nodes = self._index.all_nodes()
        scan_history = self._graph.scan_history
        caps = self._index.all_capability_tags()
        persistent_patterns = self.persistent_patterns()
        persistent_count = sum(1 for n in all_nodes if n.is_persistent)

        return RepositoryMemorySummary(
            repo_id=self._repo_id,
            total_entities=len(all_nodes),
            total_edges=self._graph.edge_count,
            scans_merged=len(scan_history),
            oldest_scan=scan_history[0] if scan_history else "",
            latest_scan=scan_history[-1] if scan_history else "",
            capabilities_detected=caps,
            persistent_patterns=persistent_patterns,
            persistent_entity_count=persistent_count,
            produced_at=datetime.now(UTC),
        )

    # ── State management ───────────────────────────────────────────────────────

    def save(self) -> None:
        """Explicitly persist current state to the MemoryStore (always writes)."""
        state = self._build_state()
        self._store.save_state(state)

    @property
    def repo_id(self) -> str:
        return self._repo_id

    @property
    def entity_count(self) -> int:
        return self._index.node_count

    @property
    def scan_history(self) -> tuple[str, ...]:
        return self._graph.scan_history

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _restore_from_store(self) -> None:
        """Load persisted state from MemoryStore on construction."""
        state = self._store.load_state(self._repo_id)
        if state is None:
            return
        for node in state.nodes:
            self._graph._nodes[node.node_id] = node
            self._index.add_node(node)
        self._graph._edges.extend(state.edges)
        self._graph._entries.extend(state.entries)
        for scan_id in state.scan_history:
            self._graph.register_scan(scan_id)
        self._created_at = state.created_at
        self._updated_at = state.updated_at

    def _build_state(self) -> MemoryState:
        return MemoryState(
            repo_id=self._repo_id,
            nodes=self._graph.all_nodes(),
            edges=self._graph.all_edges(),
            entries=self._graph.all_entries(),
            scan_history=self._graph.scan_history,
            created_at=self._created_at,
            updated_at=self._updated_at,
        )

    @staticmethod
    def _entity_to_capability_tags(entity: Any) -> tuple[str, ...]:
        """Extract capability tags from a KnowledgeEntity."""
        tags: list[str] = []
        # entity.tags is a tuple[str]
        tags.extend(getattr(entity, "tags", ()))
        # entity.attributes may contain capability hints
        attrs = getattr(entity, "attributes", {}) or {}
        if "capability" in attrs:
            tags.append(str(attrs["capability"]))
        if "owner" in attrs:
            tags.append(f"owner:{attrs['owner']}")
        if "pattern" in attrs:
            tags.append(f"pattern:{attrs['pattern']}")
        # entity_type as implicit capability
        entity_type = getattr(entity, "entity_type", None)
        if entity_type is not None:
            type_val = str(getattr(entity_type, "value", entity_type))
            tags.append(type_val)
        return tuple(sorted(set(tags)))

    @staticmethod
    def _entity_observation_ids(entity: Any) -> tuple[str, ...]:
        ev = getattr(entity, "evidence", ()) or ()
        return tuple(
            getattr(e, "evidence_id", str(e)) for e in ev
        )

    def _resolve_node_id(self, entity_id: str) -> str:
        """Resolve a KnowledgeEntity entity_id to a MemoryNode node_id (canonical_id)."""
        # First check if a node exists with this ID directly
        if entity_id in self._index.entity_index:
            return entity_id
        # Fall back to the raw ID — the edge may reference a node added in this scan
        return entity_id

    def _ingest_dna(self, dna: Any, scan_id: str, scan_time: datetime) -> None:
        """Ingest RepositoryDNA characteristics as a special MemoryNode."""
        repo_id = getattr(dna, "repository_id", self._repo_id) or self._repo_id
        dna_tags: list[str] = []

        for lang in getattr(dna, "detected_languages", ()):
            dna_tags.append(f"lang:{lang}")
        for fw in getattr(dna, "framework_indicators", ()):
            dna_tags.append(f"framework:{fw}")
        arch = getattr(dna, "architectural_style_candidates", ())
        for a in arch:
            dna_tags.append(f"arch:{a}")

        identity = StableEntityIdentity.build(
            entity_type="repository",
            entity_name=repo_id,
            repo_id=repo_id,
            capability_tags=tuple(sorted(set(dna_tags))),
        )
        node = self._graph.add_node(
            identity=identity,
            scan_id=scan_id,
            scan_time=scan_time,
            confidence=float(getattr(getattr(dna, "repository_health_score", None) or type("x", (), {"score": 1.0})(), "score", 1.0)),
            capability_tags=tuple(sorted(set(dna_tags))),
        )
        self._index.add_node(node)

    def _ingest_reasoning(self, reasoning_result: Any, scan_id: str, scan_time: datetime) -> None:
        """Ingest ReasoningResult decision types as decision-tagged nodes."""
        decisions = getattr(reasoning_result, "decisions", ()) or ()
        for decision in decisions:
            dtype = str(getattr(getattr(decision, "decision_type", ""), "value", "unknown"))
            identity = StableEntityIdentity.build(
                entity_type="decision",
                entity_name=dtype,
                capability_tags=(f"decision:{dtype}",),
            )
            node = self._graph.add_node(
                identity=identity,
                scan_id=scan_id,
                scan_time=scan_time,
                confidence=getattr(decision, "confidence", 1.0),
                capability_tags=(f"decision:{dtype}",),
            )
            self._index.add_node(node)

    def _ingest_correlation(self, correlation_result: Any, scan_id: str, scan_time: datetime) -> None:
        """Ingest CorrelationResult initiatives as initiative nodes."""
        initiatives = getattr(correlation_result, "initiatives", ()) or ()
        for initiative in initiatives:
            name = getattr(initiative, "name", "unknown_initiative")
            identity = StableEntityIdentity.build(
                entity_type="initiative",
                entity_name=name,
                capability_tags=("initiative",),
            )
            node = self._graph.add_node(
                identity=identity,
                scan_id=scan_id,
                scan_time=scan_time,
                confidence=0.9,
                capability_tags=("initiative",),
            )
            self._index.add_node(node)
