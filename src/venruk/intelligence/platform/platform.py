"""
GA-7D EngineeringIntelligencePlatform — the canonical unified API.

This is the permanent entry point for ALL consumers of Venruk's
engineering intelligence engines. No consumer should access
RepositoryMemory, KnowledgeEngine, ReasoningEngine, CorrelationEngine,
EvolutionEngine, RepositoryQueryEngine, RepositoryCapabilityEngine,
ImpactPlatform, or ExplainabilityEngine directly.

Every consumer talks only to EngineeringIntelligencePlatform.

Architecture
------------
  EngineeringIntelligencePlatform
    ├── GA-7A: EngineeringIntelligenceOrchestrator
    │     (Repository Query → Knowledge → Reasoning → Correlation → Evolution)
    ├── GA-7B: RepositoryMemory (persistent institutional memory)
    ├── GA-7C: RepositoryCapabilityEngine (capabilities, duplicates, search)
    ├── GA-7E: ExplainabilityEngine (transparency layer)
    ├── GA-7F: ImpactPlatform (impact analysis and change simulation)
    └── Unified Public API (this class)
          ├── Repository API
          ├── Knowledge API
          ├── Memory API
          ├── Capability API
          ├── Search API
          ├── Intelligence API
          ├── Explainability API
          └── Impact Analysis API

Lazy evaluation
---------------
Following GA-7A's _SENTINEL pattern: every engine is lazily computed
on first access and cached thereafter. analyze() triggers all enabled
engines eagerly.

Thread safety
-------------
NOT thread-safe. External synchronization required for concurrent access.
Frozen outputs guarantee safe reads after analysis is complete.

Performance
-----------
O(N) where N = total entities in the largest scan.
Zero duplicate computation — each engine runs at most once.
All results are immutable frozen objects — safe to share with consumers.

Trust Review
------------
Every result carries:
  - platform_api_version for schema evolution
  - engine versions for deterministic replay
  - provenance on underlying objects (via GA-5D/6A/6B/6C/7B contracts)
  - error/warning isolation (one engine failure does not abort the rest)

Ten-Year Platform Assessment
----------------------------
The EngineeringIntelligencePlatform API is designed for forward
compatibility. New engines append new fields to PlatformResult.
New methods are reserved as NotImplementedError until implemented.
The platform_api_version enables consumers to detect which API they
are interacting with and gracefully handle missing fields.
"""
from __future__ import annotations

from datetime import UTC, datetime
from time import monotonic
from typing import Any

from venruk.intelligence.platform.platform_models import (
    PLATFORM_API_VERSION,
    PlatformConfig,
    PlatformResult,
    PlatformSummary,
)
from venruk.intelligence.platform.models import OrchestratorConfig

_SENTINEL = object()


class EngineeringIntelligencePlatform:
    """
    Canonical unified API for the Venruk Engineering Intelligence Platform.

    This is the ONLY entry point consumers should use.

    Usage
    -----
    ::

        platform = EngineeringIntelligencePlatform(context=ctx)
        result = platform.analyze()

        # Read APIs
        health = platform.repository_health()
        caps = platform.capabilities()
        similar = platform.similar_capabilities("cap.123")
        results = platform.search("authentication")
        history = platform.entity_history("lid.123")

        # Summary for dashboards/CLI
        summary = platform.summary()
        print(f"Health: {summary.health_label}")
    """

    PLATFORM_VERSION: str = PLATFORM_API_VERSION

    def __init__(
        self,
        context: Any = None,
        memory: Any = None,
        config: PlatformConfig | None = None,
    ) -> None:
        """
        Initialize the platform.

        Parameters
        ----------
        context: IntelligenceContext from GA-4C.
                 Drives the GA-7A orchestrator (required for knowledge/reasoning/etc.).
        memory:  RepositoryMemory from GA-7B.
                 Drives the GA-7C capability engine and memory APIs.
                 Created lazily if not provided.
        config:  PlatformConfig to toggle which engines run.
        """
        self._config = config or PlatformConfig()
        self._context = context
        self._memory = memory

        # GA-7A orchestrator — lazily constructed
        self._orchestrator: Any = _SENTINEL

        # GA-7C capability engine — lazily constructed
        self._capability_engine: Any = _SENTINEL
        self._capability_result: Any = _SENTINEL

        # GA-7E explainability engine — lazily constructed
        self._explainability_engine: Any = _SENTINEL

        # GA-7F impact platform — lazily constructed
        self._impact_platform: Any = _SENTINEL

        # Cache slots for lazy computation
        self._cache_result: Any = _SENTINEL
        self._cache_summary: Any = _SENTINEL

    # ==================================================================
    # Core: analyze() — runs everything
    # ==================================================================

    def analyze(self) -> PlatformResult:
        """Run all enabled engines and produce a unified PlatformResult."""
        if self._cache_result is not _SENTINEL:
            return self._cache_result

        t0 = monotonic()
        errors: list[str] = []
        warnings: list[str] = []

        result_kw: dict[str, Any] = {
            "repo_id": self._config.repo_id,
            "scan_id": self._config.scan_id,
        }

        # ── GA-7A Orchestrator ──────────────────────────────────────────
        orch = None
        if self._context is not None:
            try:
                orch = self._get_orchestrator()
                result_kw["knowledge_context"] = orch.knowledge()
                result_kw["entity_count"] = getattr(
                    orch.knowledge(), "entity_count", 0
                ) if orch.knowledge() else 0
                result_kw["knowledge_version"] = getattr(
                    orch.knowledge(), "knowledge_version", ""
                ) if orch.knowledge() else ""

                # Repository DNA
                dna = orch.repository_dna()
                if dna:
                    result_kw["repository_dna"] = dna
                    result_kw["repository_health"] = orch.repository_health()

                # Summary for finding/attack_path counts
                summary = orch.summary()
                if summary:
                    result_kw["finding_count"] = getattr(summary, "finding_count", 0)
                    result_kw["attack_path_count"] = getattr(summary, "attack_path_count", 0)

                # Reasoning
                if self._config.run_reasoning:
                    reasoning = orch.reasoning()
                    if reasoning:
                        result_kw["decisions"] = getattr(reasoning, "decisions", ())
                        result_kw["insights"] = getattr(reasoning, "insights", ())
                        result_kw["reasoning_version"] = getattr(reasoning, "reasoning_version", "")

                # Correlation
                if self._config.run_correlation:
                    corr = orch.correlation()
                    if corr:
                        result_kw["initiatives"] = getattr(corr, "initiatives", ())
                        result_kw["root_causes"] = getattr(corr, "root_causes", ())
                        result_kw["correlation_version"] = getattr(corr, "correlation_version", "")

                # Evolution
                if self._config.run_evolution:
                    evo = orch.evolution()
                    if evo:
                        result_kw["evolution"] = evo
                        result_kw["evolution_version"] = getattr(evo, "evolution_version", "")

            except Exception as exc:
                errors.append(f"Orchestrator (GA-7A) failed: {exc}")

        # ── Memory (GA-7B) ──────────────────────────────────────────────
        mem = self._get_memory()
        if mem is not None and self._config.run_memory:
            try:
                ms = mem.summary()
                if ms:
                    result_kw["memory_summary"] = ms
                    result_kw["memory_entity_count"] = ms.total_entities
                    result_kw["persistent_patterns"] = mem.persistent_patterns()
                    result_kw["memory_version"] = getattr(ms, "memory_version", "")
            except Exception as exc:
                warnings.append(f"Memory summary failed: {exc}")

        # ── Capability (GA-7C) ──────────────────────────────────────────
        if self._config.run_capabilities:
            try:
                cap_engine = self._get_capability_engine()
                cap_result = cap_engine.analyze(self._get_memory())
                self._capability_result = cap_result
                result_kw["capabilities"] = cap_result.capabilities
                result_kw["capability_count"] = cap_result.capability_count
                result_kw["duplicate_reports"] = cap_result.duplicate_reports
                result_kw["recommendations"] = cap_result.recommendations
                result_kw["capability_version"] = cap_result.capability_version
            except Exception as exc:
                warnings.append(f"Capability engine (GA-7C) failed: {exc}")

        total_ms = (monotonic() - t0) * 1000
        result_kw["errors"] = tuple(errors)
        result_kw["warnings"] = tuple(warnings)
        result_kw["produced_at"] = datetime.now(UTC)
        result_kw["analysis_time_ms"] = round(total_ms, 2)

        self._cache_result = PlatformResult(**result_kw)
        return self._cache_result

    # ==================================================================
    # Repository API
    # ==================================================================

    def repository(self) -> dict[str, Any]:
        """Basic repository info."""
        result = self.analyze()
        return {
            "repo_id": result.repo_id,
            "scan_id": result.scan_id,
            "health": result.repository_health,
            "findings": result.finding_count,
            "attack_paths": result.attack_path_count,
        }

    def repository_health(self) -> float | None:
        """Repository health score (0.0-10.0)."""
        return self.analyze().repository_health

    def repository_summary(self) -> PlatformSummary:
        """High-level summary for dashboards/CLI."""
        if self._cache_summary is not _SENTINEL:
            return self._cache_summary
        self._cache_summary = PlatformSummary.from_result(self.analyze())
        return self._cache_summary

    def repository_dna(self) -> Any | None:
        """RepositoryDNA profile from GA-5C."""
        return self.analyze().repository_dna

    # ==================================================================
    # Knowledge API
    # ==================================================================

    def knowledge(self) -> Any | None:
        """EngineeringKnowledgeContext from GA-5D."""
        return self.analyze().knowledge_context

    def entities(self) -> tuple[Any, ...]:
        """All knowledge entities from RepositoryMemory."""
        mem = self._get_memory()
        if mem:
            return mem.all_entities()
        return ()

    def relationships(self) -> tuple[Any, ...]:
        """All relationships from RepositoryMemory."""
        mem = self._get_memory()
        if mem:
            return mem.graph.all_edges()
        return ()

    # ==================================================================
    # Memory API
    # ==================================================================

    def memory(self) -> Any | None:
        """RepositoryMemory instance."""
        return self._get_memory()

    def entity_history(self, entity_id: str) -> tuple[Any, ...]:
        """Timeline history for an entity."""
        mem = self._get_memory()
        if mem:
            return mem.entity_history(entity_id)
        return ()

    def timeline(self, entity_id: str) -> tuple[Any, ...]:
        """Alias for entity_history."""
        return self.entity_history(entity_id)

    def entity(self, entity_id: str) -> Any | None:
        """Look up an entity by canonical_id."""
        mem = self._get_memory()
        if mem:
            return mem.entity(entity_id)
        return None

    def compare_scans(self, scan_id_a: str, scan_id_b: str) -> dict[str, Any]:
        """Compare two scans by inspecting entity differences in memory."""
        mem = self._get_memory()
        if not mem:
            return {}
        # Find entities first seen in each scan range
        nodes = mem.all_entities()
        only_a = [n for n in nodes if n.first_seen_scan == scan_id_a]
        only_b = [n for n in nodes if n.first_seen_scan == scan_id_b]
        return {
            "scan_a": scan_id_a,
            "scan_b": scan_id_b,
            "entities_only_in_a": len(only_a),
            "entities_only_in_b": len(only_b),
        }

    # ==================================================================
    # Capability API
    # ==================================================================

    def capabilities(self) -> tuple[Any, ...]:
        """All RepositoryCapability objects."""
        return self.analyze().capabilities

    def capability(self, capability_id: str) -> Any | None:
        """Look up a capability by ID."""
        engine = self._get_capability_engine()
        return engine.capability(capability_id)

    def duplicate_check(
        self, proposed_name: str, proposed_tags: tuple[str, ...] = ()
    ) -> tuple[Any, ...]:
        """Check if a proposed capability already exists."""
        engine = self._get_capability_engine()
        return engine.duplicate_check(proposed_name, proposed_tags)

    def knowledge_reuse(
        self, query: str, top_n: int = 10, min_score: float = 0.1
    ) -> tuple[Any, ...]:
        """Search for existing capabilities matching a query."""
        mem = self._get_memory()
        if mem:
            return mem.knowledge_reuse(query, top_n=top_n, min_score=min_score)
        return ()

    def similar_capabilities(
        self, capability_id: str, top_n: int = 10
    ) -> tuple[Any, ...]:
        """Find capabilities similar to the given one."""
        engine = self._get_capability_engine()
        return engine.similar_capabilities(capability_id, top_n=top_n)

    # ==================================================================
    # Search API
    # ==================================================================

    def search(
        self, query: str, top_n: int = 20
    ) -> tuple[Any, ...]:
        """
        Unified search across capabilities, entities, and patterns.

        Delegates to RepositorySearchEngine (GA-7C).
        """
        engine = self._get_capability_engine()
        return engine.search(query, self._get_memory(), top_n=top_n)

    def capability_search(self, query: str, top_n: int = 20) -> tuple[Any, ...]:
        """Search capabilities only."""
        return self.search(query, top_n=top_n)

    # ==================================================================
    # Intelligence API
    # ==================================================================

    def recommend(self) -> tuple[Any, ...]:
        """All engineering recommendations."""
        return self.analyze().recommendations

    def decisions(self) -> tuple[Any, ...]:
        """All engineering decisions from GA-6A."""
        return self.analyze().decisions

    def initiatives(self) -> tuple[Any, ...]:
        """All engineering initiatives from GA-6B."""
        return self.analyze().initiatives

    def insights(self) -> tuple[Any, ...]:
        """All engineering insights from GA-6A."""
        return self.analyze().insights

    def reason(self, entity_id: str | None = None) -> dict[str, Any]:
        """
        Reason about a specific entity or the entire repository.

        If entity_id is provided, filters decisions relevant to that entity.
        """
        decisions = self.decisions()
        if entity_id:
            filtered = [d for d in decisions if self._decision_matches_entity(d, entity_id)]
            return {
                "entity_id": entity_id,
                "matching_decisions": len(filtered),
                "decisions": tuple(filtered),
            }
        return {
            "total_decisions": len(decisions),
            "decisions": decisions,
        }

    @staticmethod
    def _decision_matches_entity(decision: Any, entity_id: str) -> bool:
        """Check if a decision's affected entities include entity_id."""
        affected = getattr(decision, "affected_entity_ids", ()) or ()
        return entity_id in affected

    # ==================================================================
    # Explainability API
    # ==================================================================

    def explain(self, entity_id: str) -> dict[str, Any]:
        """
        Explain an entity — return its full data, history, decisions,
        and generate a human-readable explanation via GA-7E.

        This is the primary explainability entry point for the platform.
        """
        mem = self._get_memory()
        if not mem:
            return {"entity_id": entity_id, "error": "No memory available"}

        node = mem.entity(entity_id)
        if not node:
            return {"entity_id": entity_id, "found": False}

        history = mem.entity_history(entity_id)
        all_decisions = self.decisions()
        entity_decisions = tuple(
            d for d in all_decisions
            if self._decision_matches_entity(d, entity_id)
        )

        # Attempt to use GA-7E for structured explainability
        explanation_text = ""
        try:
            from venruk.intelligence.explainability.engine import (
                ExplainabilityEngine,
            )
            exp_engine = ExplainabilityEngine()
            exp_record = exp_engine.explain(node=node, memory=mem)
            explanation_text = str(exp_record) if exp_record else ""
        except Exception:
            explanation_text = (
                f"Entity {node.entity_name} ({node.entity_type}) "
                f"seen in {node.scan_count} scans. "
                f"Confidence: {node.confidence:.2f}."
            )

        return {
            "entity_id": entity_id,
            "found": True,
            "name": node.entity_name,
            "type": node.entity_type,
            "scans_seen": node.scan_count,
            "first_seen": str(node.first_seen_at) if node.first_seen_at else "",
            "last_seen": str(node.last_seen_at) if node.last_seen_at else "",
            "capability_tags": node.capability_tags,
            "history_length": len(history),
            "related_decisions": len(entity_decisions),
            "confidence": node.confidence,
            "explanation": explanation_text,
        }

    def why(self, decision_id: str) -> dict[str, Any]:
        """Explain why a decision was made."""
        for d in self.decisions():
            if getattr(d, "decision_id", "") == decision_id:
                return {
                    "decision_id": decision_id,
                    "found": True,
                    "decision_type": str(getattr(d, "decision_type", "unknown")),
                    "confidence": getattr(d, "confidence", 0.0),
                    "evidence": getattr(d, "evidence", ()),
                    "reasoning": getattr(d, "reasoning", ""),
                }
        return {"decision_id": decision_id, "found": False}

    def evidence(self, entity_id: str) -> dict[str, Any]:
        """Show evidence for an entity."""
        mem = self._get_memory()
        if not mem:
            return {}
        node = mem.entity(entity_id)
        if not node:
            return {"entity_id": entity_id, "found": False}
        return {
            "entity_id": entity_id,
            "found": True,
            "observation_ids": node.observation_ids,
            "scan_count": node.scan_count,
            "capability_tags": node.capability_tags,
        }

    def confidence(self, entity_id: str) -> float:
        """Return confidence score for an entity."""
        node = None
        mem = self._get_memory()
        if mem:
            node = mem.entity(entity_id)
        return node.confidence if node else 0.0

    def provenance(self, entity_id: str) -> dict[str, Any]:
        """Return full provenance for an entity."""
        mem = self._get_memory()
        if not mem:
            return {}
        node = mem.entity(entity_id)
        if not node:
            return {"entity_id": entity_id, "found": False}
        return {
            "entity_id": entity_id,
            "found": True,
            "first_seen_scan": node.first_seen_scan,
            "last_seen_scan": node.last_seen_scan,
            "first_seen_at": str(node.first_seen_at) if node.first_seen_at else "",
            "knowledge_version": node.knowledge_version,
            "graph_version": node.graph_version,
            "engine_version": node.engine_version,
        }

    # ==================================================================
    # Impact Analysis API
    # ==================================================================

    def impact(self, entity_id: str) -> dict[str, Any]:
        """
        Full impact analysis for an entity.

        Delegates to GA-7F ImpactPlatform for canonical impact computation.
        Returns a dict with blast radius, affected entities, capabilities,
        dependency chain, and risk assessment.
        """
        mem = self._get_memory()
        if not mem:
            return {"entity_id": entity_id, "error": "No memory available"}
        from venruk.intelligence.impact.engine import ImpactPlatform
        p = self._get_impact_platform()
        result = self.analyze()
        analysis = p.impact(
            entity_id,
            platform_result=result,
            memory=mem,
            catalog=self._get_capability_engine().catalog
            if self._get_capability_engine() else None,
        )
        return {
            "entity_id": entity_id,
            "impact_id": analysis.impact_id,
            "blast_radius": analysis.blast_radius.level.value,
            "blast_score": analysis.blast_radius.score,
            "affected_entities": list(analysis.affected_entities),
            "affected_capabilities": list(analysis.affected_capabilities),
            "affected_decisions": list(analysis.affected_decisions),
            "affected_recommendations": list(analysis.affected_recommendations),
            "affected_initiatives": list(analysis.affected_initiatives),
            "dependency_chain": list(analysis.dependency_chain),
            "owner_impact": list(analysis.owner_impact),
            "risk_delta": analysis.risk_delta,
            "confidence": analysis.confidence,
            "explanation": analysis.blast_radius.explanation,
        }

    def affected_capabilities(self, entity_id: str) -> tuple[str, ...]:
        """Capabilities that involve this entity."""
        engine = self._get_capability_engine()
        if not engine or not engine.catalog:
            return ()
        caps = engine.list_capabilities()
        return tuple(
            c.identity.canonical_name
            for c in caps
            if entity_id in c.providers or entity_id in c.consumers
        )

    def affected_services(self, entity_id: str) -> tuple[str, ...]:
        """Services that depend on or are provided by this entity."""
        return self.affected_capabilities(entity_id)

    def affected_patterns(self, entity_id: str) -> tuple[str, ...]:
        """Patterns associated with this entity."""
        mem = self._get_memory()
        if not mem:
            return ()
        node = mem.entity(entity_id)
        if not node:
            return ()
        return tuple(
            t for t in node.capability_tags if t.lower().startswith("pattern:")
        )

    def dependency_chain(self, entity_id: str, max_depth: int = 5) -> list[str]:
        """Trace the dependency chain from an entity outward (BFS — O(E))."""
        mem = self._get_memory()
        if not mem:
            return []
        from collections import deque
        graph = mem.graph
        visited: set[str] = set()
        queue: deque[tuple[str, int]] = deque([(entity_id, 0)])
        result: list[str] = []
        while queue:
            current, depth = queue.popleft()
            if current in visited or depth > max_depth:
                continue
            visited.add(current)
            result.append(current)
            # Use O(1) outgoing_edges lookup (never scan all_edges() in a loop)
            for edge in graph.outgoing_edges(current):
                if edge.target_node_id not in visited:
                    queue.append((edge.target_node_id, depth + 1))
        return result

    def blast_radius(self, entity_id: str) -> int:
        """Number of entities in the dependency chain (impact radius)."""
        return len(self.dependency_chain(entity_id))

    def simulate_change(
        self, entity_id: str, change_type: str = "modify"
    ) -> dict[str, Any]:
        """
        Simulate a change to an entity.

        Delegates to GA-7F SimulationEngine for canonical what-if analysis.
        Returns a dict with before/after impact comparison, risk delta,
        and safety assessment.
        """
        mem = self._get_memory()
        if not mem:
            return {"entity_id": entity_id, "error": "No memory available"}
        p = self._get_impact_platform()
        result = self.analyze()
        sim = p.simulate_change(
            entity_id, change_type,
            platform_result=result,
            memory=mem,
            catalog=self._get_capability_engine().catalog
            if self._get_capability_engine() else None,
        )
        return {
            "entity_id": entity_id,
            "change_type": sim.change_type,
            "simulation_id": sim.simulation_id,
            "is_safe": sim.is_safe,
            "risk_increase": sim.risk_increase,
            "confidence": sim.confidence,
            "recommendations": list(sim.recommendations),
            "impacted_entities": list(sim.impacted_entities),
        }

    # ==================================================================
    # Summary
    # ==================================================================

    def summary(self) -> PlatformSummary:
        """High-level consumer-facing summary."""
        return self.repository_summary()

    # ==================================================================
    # Internal
    # ==================================================================

    def _get_orchestrator(self) -> Any:
        """Lazy-construct the GA-7A orchestrator."""
        if self._orchestrator is not _SENTINEL:
            return self._orchestrator

        if self._context is None:
            self._orchestrator = None
            return None

        from venruk.intelligence.platform.orchestrator import (
            EngineeringIntelligenceOrchestrator,
        )

        orch_config = OrchestratorConfig(
            run_reasoning=self._config.run_reasoning,
            run_correlation=self._config.run_correlation,
            run_evolution=self._config.run_evolution,
            scan_id=self._config.scan_id,
        )
        self._orchestrator = EngineeringIntelligenceOrchestrator(
            context=self._context,
            config=orch_config,
        )
        return self._orchestrator

    def _get_memory(self) -> Any:
        """Lazy-construct the GA-7B RepositoryMemory."""
        if self._memory is not None:
            return self._memory

        from venruk.intelligence.memory.memory import RepositoryMemory

        repo_id = self._config.repo_id or (
            getattr(self._context, "scan_id", "unknown")
            if self._context else "unknown"
        )
        self._memory = RepositoryMemory(repo_id)
        return self._memory

    def _get_capability_engine(self) -> Any:
        """Lazy-construct the GA-7C RepositoryCapabilityEngine."""
        if self._capability_engine is not _SENTINEL:
            return self._capability_engine

        from venruk.intelligence.capabilities.engine import (
            RepositoryCapabilityEngine,
        )

        self._capability_engine = RepositoryCapabilityEngine()
        return self._capability_engine

    def _get_explainability_engine(self) -> Any:
        """Lazy-construct the GA-7E ExplainabilityEngine."""
        if self._explainability_engine is not _SENTINEL:
            return self._explainability_engine

        from venruk.intelligence.explainability.engine import (
            ExplainabilityEngine,
        )

        self._explainability_engine = ExplainabilityEngine()
        return self._explainability_engine

    def _get_impact_platform(self) -> Any:
        """Lazy-construct the GA-7F ImpactPlatform."""
        if self._impact_platform is not _SENTINEL:
            return self._impact_platform

        from venruk.intelligence.impact.engine import ImpactPlatform

        self._impact_platform = ImpactPlatform()
        return self._impact_platform