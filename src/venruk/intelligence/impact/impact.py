"""
GA-7F ImpactEngine — deterministic dependency traversal and impact analysis.

This engine consumes RepositoryMemory, CapabilityCatalog, and
PlatformResult to compute complete impact analysis for any engineering
entity — answering "What happens if this changes?" before any code
is modified.

Algorithm
---------
1. Build dependency chain by BFS traversal of graph edges from entity_id.
2. Collect affected capabilities by checking catalog providers/consumers.
3. Collect affected decisions/initiatives by checking affected_entity_ids.
4. Compute BlastRadius from aggregated metrics.
5. Return frozen ImpactAnalysis.

All deterministic. No ML. No LLMs. No repository traversal.
"""
from __future__ import annotations

from typing import Any

from venruk.intelligence.impact.impact_models import (
    IMPACT_VERSION,
    BlastRadius,
    ImpactAnalysis,
)


class ImpactEngine:
    """
    Deterministic impact analysis engine.

    Usage
    -----
    ::

        engine = ImpactEngine()
        analysis = engine.analyze_entity("lid.123", graph, catalog, memory, platform_result)
        print(analysis.blast_radius.level)
    """

    ENGINE_VERSION: str = IMPACT_VERSION

    def analyze_entity(
        self,
        entity_id: str,
        graph: Any = None,
        catalog: Any = None,
        memory: Any = None,
        platform_result: Any = None,
        max_depth: int = 10,
    ) -> ImpactAnalysis:
        """
        Compute complete impact analysis for an entity.

        Parameters
        ----------
        entity_id:        canonical_id of the entity (MemoryNode.node_id).
        graph:            PersistentSemanticGraph from RepositoryMemory.
        catalog:          CapabilityCatalog from GA-7C.
        memory:           RepositoryMemory instance.
        platform_result:  GA-7D PlatformResult (for decisions/initiatives).

        Returns
        -------
        ImpactAnalysis with full dependency chain, blast radius, and
        affected objects.
        """
        # Step 1: Dependency chain via BFS
        chain = self._dependency_chain(entity_id, graph, max_depth)

        # Step 2: Affected capabilities
        affected_caps: list[str] = []
        if catalog:
            for cap in getattr(catalog, "list_capabilities", lambda: ())():
                providers = getattr(cap, "providers", ()) or ()
                consumers = getattr(cap, "consumers", ()) or ()
                if entity_id in providers or entity_id in consumers:
                    affected_caps.append(
                        getattr(cap.identity, "canonical_name", str(cap))
                    )

        # Step 3: Affected decisions
        affected_decs: list[str] = []
        if platform_result:
            for d in getattr(platform_result, "decisions", ()) or ():
                affected = getattr(d, "affected_entity_ids", ()) or ()
                if entity_id in affected:
                    affected_decs.append(getattr(d, "decision_id", ""))

        # Step 4: Affected recommendations
        affected_recs: list[str] = []
        if platform_result:
            for r in getattr(platform_result, "recommendations", ()) or ():
                affected = getattr(r, "affected_entity_ids", ()) or ()
                if entity_id in affected:
                    affected_recs.append(getattr(r, "recommendation_id", ""))

        # Step 5: Affected initiatives
        affected_inits: list[str] = []
        if platform_result:
            for i in getattr(platform_result, "initiatives", ()) or ():
                affected = getattr(i, "affected_entity_ids", ()) or ()
                if entity_id in affected:
                    affected_inits.append(getattr(i, "initiative_id", ""))

        # Step 6: Affected patterns
        affected_patterns: list[str] = []
        if memory:
            node = memory.entity(entity_id)
            if node:
                affected_patterns = [
                    t for t in node.capability_tags
                    if t.lower().startswith("pattern:")
                ]

        # Step 7: Owner impact
        owner_impact: list[str] = []
        if memory:
            node = memory.entity(entity_id)
            if node:
                owner_impact = [
                    t[6:] for t in node.capability_tags
                    if t.lower().startswith("owner:")
                ]

        # Step 8: Blast radius
        blast = BlastRadius.compute(
            dependency_depth=len(chain),
            affected_entity_count=len(chain),
            capability_references=len(affected_caps),
            owner_spread=len(owner_impact),
            reasoning_references=len(affected_decs),
            correlation_references=len(affected_inits),  # initiatives = correlations
            recommendation_references=len(affected_recs),
        )

        # Confidence: higher when more data sources contribute
        confidence = min(1.0, 0.3 + 0.05 * (
            (1 if chain else 0)
            + (1 if affected_caps else 0)
            + (1 if affected_decs else 0)
            + (1 if affected_recs else 0)
            + (1 if affected_inits else 0)
        ))

        # Extract trust versions from available sources
        mem_version = ""
        platform_version = ""
        if memory:
            ms = memory.summary()
            mem_version = getattr(ms, "memory_version", "")
        if platform_result:
            platform_version = getattr(platform_result, "platform_api_version", "")

        return ImpactAnalysis.build(
            entity_id=entity_id,
            entity_type="entity",
            blast_radius=blast,
            affected_entities=tuple(chain[1:]) if len(chain) > 1 else (),
            affected_capabilities=tuple(affected_caps),
            affected_patterns=tuple(affected_patterns),
            affected_decisions=tuple(affected_decs),
            affected_recommendations=tuple(affected_recs),
            affected_initiatives=tuple(affected_inits),
            dependency_chain=tuple(chain),
            owner_impact=tuple(owner_impact),
            confidence=round(confidence, 4),
            memory_version=mem_version,
            platform_api_version=platform_version,
        )

    def analyze_capability(
        self,
        capability_id: str,
        catalog: Any = None,
        platform_result: Any = None,
    ) -> ImpactAnalysis:
        """Analyze impact of a capability changing."""
        affected_entities: list[str] = []
        if catalog:
            cap = catalog.find(capability_id)
            if cap:
                affected_entities = list(cap.consumers) + list(cap.providers)

        blast = BlastRadius.compute(
            dependency_depth=1,
            affected_entity_count=len(affected_entities),
            capability_references=1,
        )

        affected_decs: list[str] = []
        if platform_result:
            for d in getattr(platform_result, "decisions", ()) or ():
                if capability_id in (getattr(d, "affected_entity_ids", ()) or ()):
                    affected_decs.append(getattr(d, "decision_id", ""))

        return ImpactAnalysis.build(
            entity_id=capability_id,
            entity_type="capability",
            blast_radius=blast,
            affected_entities=tuple(affected_entities),
            affected_decisions=tuple(affected_decs),
        )

    def _dependency_chain(
        self, entity_id: str, graph: Any, max_depth: int
    ) -> list[str]:
        """BFS traversal of graph edges from entity_id — O(E) using outgoing_edges."""
        if graph is None:
            return [entity_id]
        from collections import deque
        visited: set[str] = set()
        queue: deque[tuple[str, int]] = deque([(entity_id, 0)])
        result: list[str] = []
        while queue:
            current, depth = queue.popleft()
            if current in visited or depth > max_depth:
                continue
            visited.add(current)
            result.append(current)
            # Use O(1) outgoing_edges lookup — never scan all_edges() in a loop
            for edge in getattr(graph, "outgoing_edges", lambda _: ())(current):
                if edge.target_node_id not in visited:
                    queue.append((edge.target_node_id, depth + 1))
        return result


    def blast_radius(
        self,
        entity_id: str,
        graph: Any = None,
        catalog: Any = None,
        memory: Any = None,
        platform_result: Any = None,
    ) -> BlastRadius:
        """Compute blast radius only (lightweight)."""
        analysis = self.analyze_entity(
            entity_id, graph=graph, catalog=catalog,
            memory=memory, platform_result=platform_result,
        )
        return analysis.blast_radius