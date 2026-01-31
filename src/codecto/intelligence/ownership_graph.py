"""
Ownership Graph Builder — Phase D1.

Converts ``OwnershipEngine`` output into graph-backed ownership by creating
``TEAM`` and ``OWNER`` nodes, ``OWNS`` edges (owner → finding), and
``RESPONSIBLE_FOR`` edges (owner → file).  Each node and edge carries
``AnalysisEvidence`` provenance recording the resolution method and source
artefacts.

Design principles
-----------------
1. **Additive only.**  ``OwnershipGraphBuilder.build()`` never removes nodes or
   edges.  It is safe to call on a graph that already has ownership nodes
   created by an earlier ``enrich_findings(graph=...)`` call.
2. **No re-resolution.**  The builder consumes findings that have *already* been
   enriched by ``OwnershipEngine.enrich_findings()`` (i.e., ``finding.owner``
   and ``finding.metadata["ownership_resolution_method"]`` are set).  It never
   re-invokes subprocess calls.
3. **Deterministic IDs.**  Node and edge IDs are derived from owner names using
   ``GraphIdResolver.format_team_id()`` / ``format_owner_id()``.  Same input
   always produces the same IDs.
4. **Team vs individual.** A finding resolved via "CODEOWNERS", "Service
   Metadata", or "Fallback" is attributed to a ``TEAM`` node (slug-like
   owner).  A finding resolved via "Git History" or "Git Blame" is attributed
   to an ``OWNER`` node (human name).
5. **Provenance.**  ``AnalysisEvidence`` is attached to every node and edge
   via a serialised ``evidence`` property, enabling downstream consumers to
   trace why a relationship was established.

Node ID scheme
--------------
  TEAM  : ``team:<owner_name>``   (e.g. ``team:@backend-team``)
  OWNER : ``owner:<owner_name>``  (e.g. ``owner:Alice Smith``)

Both are built by ``GraphIdResolver`` static methods.

Query helpers
-------------
Module-level helpers are provided for the two most common traversals:

  ``findings_for_owner(graph, owner_id)``
      Returns IDs of all VULNERABILITY/SECRET/DEPENDENCY finding nodes
      reachable via ``OWNS`` edges from *owner_id*.

  ``files_for_owner(graph, owner_id)``
      Returns IDs of all ``FILE`` nodes reachable via ``RESPONSIBLE_FOR``
      edges from *owner_id*.

Both helpers operate in O(out-degree) time for the given owner node.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from codecto.intelligence.analysis_provenance import (
    AnalysisEvidence,
    EvidenceKind,
    EvidenceRef,
)
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.utils.logger import get_logger

if TYPE_CHECKING:
    from codecto.core.models import Finding

logger = get_logger(__name__)

# Resolution methods that indicate a team (slug-like) owner rather than an
# individual.  Keep this list in sync with OwnershipEngine.resolve_owner().
_TEAM_METHODS: frozenset[str] = frozenset({"CODEOWNERS", "Service Metadata", "Fallback"})
_INDIVIDUAL_METHODS: frozenset[str] = frozenset({"Git History", "Git Blame"})

_PRODUCER = "ownership_graph_builder.v1"


# ── Result models ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class OwnershipBuildResult:
    """
    Summary of what ``OwnershipGraphBuilder.build()`` created.

    All node-ID collections are stored as ``tuple[str, ...]`` (sorted
    deterministically) to guarantee identical output for identical input.
    """

    team_node_ids: tuple[str, ...] = field(default_factory=tuple)
    """IDs of ``TEAM`` nodes created or updated."""

    owner_node_ids: tuple[str, ...] = field(default_factory=tuple)
    """IDs of ``OWNER`` (individual) nodes created or updated."""

    owns_edge_count: int = 0
    """Number of ``OWNS`` edges written."""

    responsible_for_edge_count: int = 0
    """Number of ``RESPONSIBLE_FOR`` edges written."""

    findings_processed: int = 0
    """Total findings processed (includes findings with no location)."""

    @property
    def total_nodes(self) -> int:
        return len(self.team_node_ids) + len(self.owner_node_ids)


# ── OwnershipGraphBuilder ─────────────────────────────────────────────────────

class OwnershipGraphBuilder:
    """
    Materialises graph-backed ownership from pre-enriched findings.

    Call ``build(findings)`` after ``OwnershipEngine.enrich_findings()``
    has already set ``finding.owner`` and
    ``finding.metadata["ownership_resolution_method"]`` on every finding.

    The builder is stateless between ``build()`` calls; a single instance
    can be reused across multiple finding lists sharing the same graph.
    """

    def __init__(self, graph: KnowledgeGraph) -> None:
        self._graph = graph

    # ── Public API ────────────────────────────────────────────────────────────

    def build(self, findings: list["Finding"]) -> OwnershipBuildResult:
        """
        Create/update ownership nodes and edges for all *findings*.

        Args:
            findings: Findings already enriched by ``OwnershipEngine``
                      (``finding.owner`` and ``finding.metadata
                      ["ownership_resolution_method"]`` must be set).

        Returns:
            ``OwnershipBuildResult`` summarising what was created.
        """
        team_nodes: set[str] = set()
        owner_nodes: set[str] = set()
        owns_count = 0
        responsible_for_count = 0

        for finding in findings:
            owner_name: str = finding.owner or "Unknown"
            method: str = finding.metadata.get("ownership_resolution_method", "Fallback")

            # Determine node type and ID
            node_id, node_type = self._resolve_owner_node(owner_name, method)

            # Upsert the owner node
            self._ensure_owner_node(node_id, node_type, owner_name, method)

            if node_type == NodeType.TEAM:
                team_nodes.add(node_id)
            else:
                owner_nodes.add(node_id)

            # OWNS edge: owner → finding
            evidence = self._build_edge_evidence(owner_name, method, finding.id, "owns")
            self._graph.add_edge(
                node_id,
                finding.id,
                EdgeType.OWNS,
                {"method": method, "evidence": evidence.to_dict()},
            )
            owns_count += 1

            # RESPONSIBLE_FOR edge: owner → file (if finding has a location)
            if finding.location and finding.location.file_path:
                file_id = GraphIdResolver.format_file_id(finding.location.file_path)
                # Ensure file node exists (may already exist from GraphStage)
                if file_id not in self._graph.graph:
                    self._graph.add_node(
                        file_id,
                        NodeType.FILE,
                        {"path": finding.location.file_path},
                    )
                resp_evidence = self._build_edge_evidence(
                    owner_name, method, file_id, "responsible_for"
                )
                self._graph.add_edge(
                    node_id,
                    file_id,
                    EdgeType.RESPONSIBLE_FOR,
                    {"method": method, "evidence": resp_evidence.to_dict()},
                )
                responsible_for_count += 1

        logger.debug(
            "ownership_graph_built",
            team_nodes=len(team_nodes),
            owner_nodes=len(owner_nodes),
            owns_edges=owns_count,
            responsible_for_edges=responsible_for_count,
        )

        return OwnershipBuildResult(
            team_node_ids=tuple(sorted(team_nodes)),
            owner_node_ids=tuple(sorted(owner_nodes)),
            owns_edge_count=owns_count,
            responsible_for_edge_count=responsible_for_count,
            findings_processed=len(findings),
        )

    # ── Internal helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _resolve_owner_node(owner_name: str, method: str) -> tuple[str, NodeType]:
        """
        Return ``(node_id, node_type)`` for the given owner + resolution method.

        Team methods → ``TEAM`` node (``team:<name>``).
        Individual methods → ``OWNER`` node (``owner:<name>``).
        """
        if method in _TEAM_METHODS:
            return GraphIdResolver.format_team_id(owner_name), NodeType.TEAM
        return GraphIdResolver.format_owner_id(owner_name), NodeType.OWNER

    def _ensure_owner_node(
        self,
        node_id: str,
        node_type: NodeType,
        owner_name: str,
        method: str,
    ) -> None:
        """Create or update the owner node with provenance."""
        evidence = AnalysisEvidence.from_refs(
            [
                EvidenceRef(
                    EvidenceKind.OWNER,
                    owner_name,
                    detail=f"Resolved via {method}",
                ),
                EvidenceRef(
                    EvidenceKind.HEURISTIC,
                    f"ownership_method={method}",
                    detail="Resolution tier used to determine this owner",
                ),
            ],
            producer=_PRODUCER,
        )
        self._graph.add_node(
            node_id,
            node_type,
            {
                "name": owner_name,
                "resolution_method": method,
                "evidence": evidence.to_dict(),
            },
        )

    @staticmethod
    def _build_edge_evidence(
        owner_name: str,
        method: str,
        target_id: str,
        relationship: str,
    ) -> AnalysisEvidence:
        return AnalysisEvidence.from_refs(
            [
                EvidenceRef(
                    EvidenceKind.OWNER,
                    owner_name,
                    detail=f"{relationship} via {method}",
                ),
                EvidenceRef(
                    EvidenceKind.GRAPH_NODE,
                    target_id,
                    detail="Target of the ownership relationship",
                ),
            ],
            producer=_PRODUCER,
        )


# ── Module-level graph query helpers ─────────────────────────────────────────

def findings_for_owner(graph: KnowledgeGraph, owner_id: str) -> list[str]:
    """
    Return IDs of all finding nodes (VULNERABILITY / SECRET / DEPENDENCY)
    reachable via ``OWNS`` edges from *owner_id*.

    If *owner_id* is not present in the graph an empty list is returned.

    Complexity: O(out-degree of *owner_id*).

    Args:
        graph:    The ``KnowledgeGraph`` to query.
        owner_id: A ``TEAM`` or ``OWNER`` node ID (e.g. ``"team:@backend"``
                  or ``"owner:Alice Smith"``).

    Returns:
        Sorted list of finding node IDs.
    """
    if owner_id not in graph.graph:
        return []

    _finding_types = {NodeType.VULNERABILITY, NodeType.SECRET, NodeType.DEPENDENCY}
    result: list[str] = []

    for _, target, edata in graph.graph.out_edges(owner_id, data=True):
        if edata.get("type") != EdgeType.OWNS:
            continue
        target_type = graph.graph.nodes[target].get("type")
        if target_type in _finding_types:
            result.append(target)

    return sorted(result)


def files_for_owner(graph: KnowledgeGraph, owner_id: str) -> list[str]:
    """
    Return IDs of all ``FILE`` nodes reachable via ``RESPONSIBLE_FOR`` edges
    from *owner_id*.

    If *owner_id* is not present in the graph an empty list is returned.

    Complexity: O(out-degree of *owner_id*).

    Args:
        graph:    The ``KnowledgeGraph`` to query.
        owner_id: A ``TEAM`` or ``OWNER`` node ID.

    Returns:
        Sorted list of file node IDs.
    """
    if owner_id not in graph.graph:
        return []

    result: list[str] = []
    for _, target, edata in graph.graph.out_edges(owner_id, data=True):
        if edata.get("type") != EdgeType.RESPONSIBLE_FOR:
            continue
        target_type = graph.graph.nodes[target].get("type")
        if target_type == NodeType.FILE:
            result.append(target)

    return sorted(result)
