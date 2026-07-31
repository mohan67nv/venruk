"""Impact Analysis facade (E2) — blast radius per Root Cause.

REUSES the Knowledge Graph exported on the IntelligenceBundle
(``knowledge_graph`` dict) and reachability semantics from
``venruk.intelligence.reachability_analyzer`` verdict vocabulary
(reachable | unreachable | unknown). No graph rebuild here — the facade
consumes already-derived intelligence only (build-order compliance).
"""
from __future__ import annotations

from typing import Any

from venruk.product.execution.models import ImpactAnalysis, RootCause


class ImpactAnalysisService:
    """Annotate Root Causes with deterministic blast-radius estimates."""

    def analyze(
        self,
        root_cause: RootCause,
        *,
        findings: tuple[Any, ...] | list[Any] = (),
        knowledge_graph: dict[str, Any] | None = None,
    ) -> ImpactAnalysis:
        folded = set(root_cause.folded_finding_ids)
        components: set[str] = set()
        reachable_hits = 0
        attack_paths = 0

        for finding in findings or ():
            fid = str(getattr(finding, "id", None) or getattr(finding, "finding_id", ""))
            if fid not in folded:
                continue
            location = getattr(finding, "location", None)
            file_path = str(getattr(location, "file_path", "") or "")
            if file_path:
                components.add(file_path)
            metadata = getattr(finding, "metadata", None) or {}
            if isinstance(metadata, dict):
                verdict = str(metadata.get("reachability", "")).lower()
                if verdict == "reachable":
                    reachable_hits += 1
                attack_paths += int(metadata.get("attack_paths", 0) or 0)

        graph_nodes = 0
        if knowledge_graph:
            entities = knowledge_graph.get("entities") or knowledge_graph.get("nodes") or ()
            graph_nodes = len(entities) if hasattr(entities, "__len__") else 0

        if reachable_hits > 0:
            reachability = "reachable"
        elif components and knowledge_graph is not None:
            reachability = "unreachable"
        else:
            reachability = "unknown"

        # Deterministic score: component spread relative to graph size,
        # floored by folded-finding volume.
        spread = len(components)
        if graph_nodes > 0:
            score = min(1.0, spread / max(graph_nodes, 1) + 0.05 * len(folded))
        else:
            score = min(1.0, 0.1 * spread + 0.05 * len(folded))

        return ImpactAnalysis(
            root_cause_id=root_cause.root_cause_id,
            affected_components=tuple(sorted(components)),
            reachability=reachability,
            attack_paths_n=attack_paths,
            blast_radius_score=round(score, 4),
        )
