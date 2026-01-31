"""
AttackPathBuilder — Phase C4.

Materializes deterministic ``AttackPath`` records from an existing
``ReachabilityReport`` produced by ``ReachabilityAnalyzer``.

Responsibilities
----------------
1. Convert reachable-finding entries in ``ReachabilityReport`` into fully
   populated ``AttackPath`` records.
2. Produce deterministic IDs and ordering: same inputs → identical output.
3. Enrich each path with node labels queried from the ``KnowledgeGraph``.
4. Annotate uncertain (AMBIGUOUS) hops in the explain string.
5. Attach ``UnresolvedCall`` diagnostics adjacent to each path.
6. Produce a summary ``BuildSummary`` with counts and provenance.

Non-responsibilities
--------------------
- No graph traversal.
- No reachability re-calculation.
- No verdict or confidence changes.
- No graph, finding, or report mutations.

Usage
-----
::

    analyzer   = ReachabilityAnalyzer(graph, csr, entrypoints)
    report     = analyzer.analyze_all(findings)
    builder    = AttackPathBuilder(graph, report, entrypoints)
    result     = builder.build()
    # result.attack_paths  — deterministically ordered list[AttackPath]
    # result.summary       — BuildSummary with counts

Design notes
------------
``AttackPathBuilder`` is a *materializer*, not a traverser.  All paths are
taken verbatim from ``ReachabilityReport.attack_paths`` (already built by
``ReachabilityAnalyzer._build_attack_path``).  The builder's job is to:

  a) Guarantee the final list is deterministically ordered.
  b) Enrich each path with human-readable explain text and node labels.
  c) Attach adjacent ``UnresolvedCall`` records for triage consumers.
  d) Provide a stable ``BuildResult`` container that C5+ can consume.

Determinism contract
--------------------
Given identical graph, report, and entrypoints, ``build()`` MUST produce:
  - identical ``AttackPath.id`` values (guaranteed by the model's
    ``__post_init__`` hash over entrypoint_id + path + finding_id).
  - identical ``BuildResult.attack_paths`` list ordering (sorted by
    ``(finding_id, entrypoint_id, path_repr)``).
  - identical serialized JSON output.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from codecto.intelligence.graph import KnowledgeGraph, NodeType
from codecto.intelligence.reachability_models import (
    AttackPath,
    EdgeDescriptor,
    Entrypoint,
    ReachabilityReport,
    ReachabilityStatus,
    UnresolvedCall,
)
from codecto.utils.logger import get_logger

if TYPE_CHECKING:
    pass

logger = get_logger(__name__)


# ── Result types ──────────────────────────────────────────────────────────────

@dataclass
class BuildSummary:
    """
    Counts and provenance metadata for a single ``AttackPathBuilder.build()``
    run.  Consumed by RiskStage, CLI, and audit logs.
    """

    total_paths: int = 0
    """Number of ``AttackPath`` records produced."""

    reachable_findings: int = 0
    """Number of distinct finding IDs that have at least one path."""

    entrypoints_used: int = 0
    """Number of distinct entrypoint IDs that appear in at least one path."""

    max_path_length: int = 0
    """Length of the longest path (number of nodes including endpoints)."""

    min_path_length: int = 0
    """Length of the shortest path."""

    created_by: str = "attack_path_builder.v1"
    """Version tag for provenance."""

    def to_dict(self) -> dict:
        return {
            "total_paths": self.total_paths,
            "reachable_findings": self.reachable_findings,
            "entrypoints_used": self.entrypoints_used,
            "max_path_length": self.max_path_length,
            "min_path_length": self.min_path_length,
            "created_by": self.created_by,
        }


@dataclass
class BuildResult:
    """
    Immutable output of a single ``AttackPathBuilder.build()`` invocation.

    ``attack_paths`` is deterministically ordered and ready for direct
    consumption by ``RiskStage``, CLI commands, and the Fix Agent.
    """

    attack_paths: list[AttackPath] = field(default_factory=list)
    """All materialized attack paths, sorted for deterministic output."""

    summary: BuildSummary = field(default_factory=BuildSummary)
    """Counts and provenance."""

    def paths_for_finding(self, finding_id: str) -> list[AttackPath]:
        """Return all paths leading to ``finding_id``, in stable order."""
        return [p for p in self.attack_paths if p.finding_id == finding_id]

    def paths_from_entrypoint(self, entrypoint_id: str) -> list[AttackPath]:
        """Return all paths originating from ``entrypoint_id``."""
        return [p for p in self.attack_paths if p.entrypoint_id == entrypoint_id]

    def to_dict(self) -> dict:
        return {
            "summary": self.summary.to_dict(),
            "attack_paths": [p.to_dict() for p in self.attack_paths],
        }


# ── AttackPathBuilder ─────────────────────────────────────────────────────────

class AttackPathBuilder:
    """
    Produces deterministic ``AttackPath`` records from ``ReachabilityReport``.

    Args:
        graph:       ``KnowledgeGraph`` used for node-label enrichment only.
                     Never mutated.
        report:      ``ReachabilityReport`` produced by ``ReachabilityAnalyzer``.
                     Never mutated.
        entrypoints: ``Entrypoint`` list from ``EntrypointDetector``.
                     Used to resolve entrypoint labels and cross-check IDs.

    All reachability verdicts, confidence values, and path node lists are
    taken verbatim from ``report``.  The builder never re-calculates any of
    these values.
    """

    _CREATED_BY = "attack_path_builder.v1"

    def __init__(
        self,
        graph: KnowledgeGraph,
        report: ReachabilityReport,
        entrypoints: list[Entrypoint],
    ) -> None:
        self._graph = graph
        self._report = report
        self._entrypoints = list(entrypoints)

        # Lazy: built on first build() call
        self._ep_index: dict[str, Entrypoint] | None = None
        self._unresolved_by_caller: dict[str, list[UnresolvedCall]] | None = None

    # ── Public API ────────────────────────────────────────────────────────────

    def build(self) -> BuildResult:
        """
        Materialize all attack paths from the report.

        Returns a ``BuildResult`` with deterministically ordered paths and a
        ``BuildSummary``.  Idempotent: calling ``build()`` multiple times with
        the same inputs produces identical output.
        """
        self._build_indexes()

        materialized: list[AttackPath] = []
        for ap in self._report.attack_paths:
            meta = self._report.finding_meta.get(ap.finding_id)
            if meta is None or meta.status != ReachabilityStatus.REACHABLE:
                # Only emit paths for REACHABLE findings.
                continue
            enriched = self._enrich(ap)
            materialized.append(enriched)

        # Deterministic ordering: (finding_id, entrypoint_id, path-as-tuple)
        materialized.sort(
            key=lambda ap: (ap.finding_id, ap.entrypoint_id, tuple(ap.path))
        )

        summary = self._make_summary(materialized)
        logger.debug(
            "AttackPathBuilder: materialized %d paths for %d findings",
            summary.total_paths,
            summary.reachable_findings,
        )
        return BuildResult(attack_paths=materialized, summary=summary)

    # ── Index construction ────────────────────────────────────────────────────

    def _build_indexes(self) -> None:
        """Build lookup indexes on first call; idempotent."""
        if self._ep_index is not None:
            return

        # Entrypoint ID → Entrypoint
        self._ep_index = {ep.id: ep for ep in self._entrypoints}

        # Caller node_id → list[UnresolvedCall] from report
        self._unresolved_by_caller: dict[str, list[UnresolvedCall]] = {}
        for uc in self._report.unresolved_calls:
            self._unresolved_by_caller.setdefault(uc.caller_node_id, []).append(uc)

    # ── Path enrichment ───────────────────────────────────────────────────────

    def _enrich(self, ap: AttackPath) -> AttackPath:
        """
        Return a new ``AttackPath`` with enriched explain text, canonical edge
        types queried from the graph, and adjacent ``UnresolvedCall`` records.

        The path node list, ID, entrypoint_id, finding_id, and confidence are
        taken verbatim from ``ap`` — they are NOT recalculated.
        """
        path = ap.path
        edges = self._build_edges(path)
        explain = self._build_explain(ap)
        adjacent_unresolved = self._adjacent_unresolved(path)

        return AttackPath(
            finding_id=ap.finding_id,
            entrypoint_id=ap.entrypoint_id,
            path=list(path),
            edges=edges,
            confidence=ap.confidence,
            explain=explain,
            unresolved_calls_near_path=adjacent_unresolved,
            created_by=self._CREATED_BY,
        )

    def _build_edges(self, path: list[str]) -> list[EdgeDescriptor]:
        """
        Build edge descriptors for each consecutive pair in ``path``.

        The edge type is resolved from the graph when an edge exists; falls
        back to ``"CALLS"`` for edges that were in the BFS but are not
        materialised as graph edges (e.g. synthetic edges from CallSite data).
        """
        edges: list[EdgeDescriptor] = []
        for i in range(len(path) - 1):
            src, dst = path[i], path[i + 1]
            edge_type = "CALLS"
            if self._graph.graph.has_edge(src, dst):
                edata = self._graph.graph[src][dst]
                et = edata.get("type")
                if et is not None:
                    edge_type = et.value if hasattr(et, "value") else str(et)
            edges.append(
                EdgeDescriptor(source_id=src, target_id=dst, edge_type=edge_type)
            )
        return edges

    def _build_explain(self, ap: AttackPath) -> str:
        """
        Build a human-readable explanation for the path.

        Format:
          - 0 hops (entrypoint IS the finding location):
              "Finding directly inside entrypoint <label>"
          - 1 hop:
              "<ep_label> → <target_label> [via <edge_type>]"
          - N hops:
              "<ep_label> → … → <target_label> (N hops, confidence: <level>)"

        Uncertain (AMBIGUOUS) hops are flagged with a ``[~]`` marker.
        """
        path = ap.path
        hops = len(path) - 1

        ep_label = self._node_label(path[0])
        target_label = self._node_label(path[-1]) if path else ep_label

        uncertain_count = self._count_uncertain_hops(ap)
        uncertain_suffix = (
            f", {uncertain_count} ambiguous hop{'s' if uncertain_count != 1 else ''}"
            if uncertain_count
            else ""
        )

        if hops == 0:
            return f"Finding directly inside entrypoint {ep_label}"
        if hops == 1:
            edge_type = ap.edges[0].edge_type if ap.edges else "CALLS"
            return (
                f"{ep_label} → {target_label}"
                f" [via {edge_type}]{uncertain_suffix}"
            )
        return (
            f"{ep_label} → … → {target_label}"
            f" ({hops} hops, confidence: {ap.confidence.value}{uncertain_suffix})"
        )

    def _adjacent_unresolved(self, path: list[str]) -> list[UnresolvedCall]:
        """
        Return ``UnresolvedCall`` records for callers that appear in ``path``.

        "Adjacent" means: a callable on the path has unresolved outgoing calls
        that could hide additional paths.  These are advisory — they do not
        invalidate the path.
        """
        if self._unresolved_by_caller is None:
            return []
        result: list[UnresolvedCall] = []
        seen: set[str] = set()
        for node_id in path:
            for uc in self._unresolved_by_caller.get(node_id, []):
                key = f"{uc.caller_node_id}:{uc.callee_name}:{uc.line_number}"
                if key not in seen:
                    seen.add(key)
                    result.append(uc)
        return result

    # ── Node label resolution ─────────────────────────────────────────────────

    def _node_label(self, node_id: str) -> str:
        """
        Return a short human-readable label for a graph node.

        Priority:
          1. ``label`` property on the node
          2. ``name`` property (function/class name)
          3. last segment of ``path`` property (filename)
          4. node_id stripped of prefix (e.g. ``func:src/a.py:foo`` → ``foo``)
          5. raw ``node_id``
        """
        if node_id not in self._graph.graph:
            return _strip_node_id(node_id)
        data = self._graph.graph.nodes[node_id]
        if data.get("label"):
            return str(data["label"])
        if data.get("name"):
            return str(data["name"])
        if data.get("path"):
            return str(data["path"]).split("/")[-1]
        return _strip_node_id(node_id)

    # ── Uncertain-hop counting ────────────────────────────────────────────────

    def _count_uncertain_hops(self, ap: AttackPath) -> int:
        """
        Count how many edges in the path were traversed as AMBIGUOUS/uncertain.

        We approximate this from the path confidence and the entrypoint's base
        confidence: each tier degradation corresponds to one uncertain hop.
        The approximation is conservative (may undercount when both entrypoint
        confidence and ambiguous hops contribute).
        """
        from codecto.intelligence.reachability_models import ReachabilityConfidence

        conf_rank = {
            ReachabilityConfidence.HIGH: 3,
            ReachabilityConfidence.MEDIUM: 2,
            ReachabilityConfidence.LOW: 1,
        }
        ep = self._ep_index.get(ap.entrypoint_id) if self._ep_index else None
        ep_conf = ep.confidence if ep else ReachabilityConfidence.HIGH
        degradation = conf_rank.get(ep_conf, 3) - conf_rank.get(ap.confidence, 1)
        return max(0, degradation)

    # ── Summary ───────────────────────────────────────────────────────────────

    @staticmethod
    def _make_summary(paths: list[AttackPath]) -> BuildSummary:
        if not paths:
            return BuildSummary(created_by=AttackPathBuilder._CREATED_BY)
        lengths = [p.length for p in paths]
        return BuildSummary(
            total_paths=len(paths),
            reachable_findings=len({p.finding_id for p in paths}),
            entrypoints_used=len({p.entrypoint_id for p in paths}),
            max_path_length=max(lengths),
            min_path_length=min(lengths),
            created_by=AttackPathBuilder._CREATED_BY,
        )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _strip_node_id(node_id: str) -> str:
    """
    Return a short display token from a canonical node ID.

    ``"func:src/api/routes.py:get_users"``  →  ``"get_users"``
    ``"callable:python:src/a.py:foo:1-10"`` →  ``"foo"``
    ``"file:src/api.py"``                   →  ``"api.py"``
    """
    parts = node_id.split(":")
    if len(parts) >= 3:
        # callable:python:path:name:range — name is index 3
        if parts[0] == "callable" and len(parts) >= 4:
            return parts[3]
        # func:path:name — name is last
        if parts[0] in ("func", "file"):
            return parts[-1].split("/")[-1]
    # fallback: last colon-segment
    return parts[-1].split("/")[-1]
