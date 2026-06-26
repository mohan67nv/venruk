"""
Repository Knowledge Graph Engine.

Builds a directed graph using networkx to track relationships between:
- Files
- Functions
- Dependencies
- Vulnerabilities / Findings

Schema versioning
-----------------
Every ``KnowledgeGraph`` instance carries a ``schema_version`` attribute
(``"kg.v1"`` from Phase A onwards).  The version is stored on the graph object
itself rather than on individual nodes.  Use ``GraphValidator`` to check whether
a graph's nodes and edges conform to the current schema contract.

Optional node/edge metadata (Phase A)
--------------------------------------
``add_node()`` and ``add_edge()`` accept arbitrary ``properties`` dicts.
New code SHOULD include the optional Phase A fields in those dicts:

    ``source``      — which system produced this node/edge (see ``NodeSource``).
    ``confidence``  — producer certainty (see ``ConfidenceValue``).
    ``aliases``     — list of alternate IDs (list of str).
    ``label``       — human-readable display name.

Existing callers are not required to supply these fields; the validator will
report INFO-level notices for missing optional properties.

See ``graph_schema.py`` for the full contract and ``graph_ids.py`` for the
``GraphIdResolver`` that resolves IDs consistently across consumers.
"""

from __future__ import annotations

import enum
from typing import Any

import networkx as nx

from venruk.core.models import Finding, ScanResult
from venruk.intelligence.graph_schema import GRAPH_SCHEMA_VERSION
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class NodeType(str, enum.Enum):
    REPOSITORY = "REPOSITORY"
    FILE = "FILE"
    CLASS = "CLASS"
    FUNCTION = "FUNCTION"
    API = "API"
    SERVICE = "SERVICE"
    DATABASE = "DATABASE"
    TEAM = "TEAM"
    BUSINESS_UNIT = "BUSINESS_UNIT"
    OWNER = "OWNER"
    CLOUD_RESOURCE = "CLOUD_RESOURCE"
    DEPENDENCY = "DEPENDENCY"
    VULNERABILITY = "VULNERABILITY"
    SECRET = "SECRET"


class EdgeType(str, enum.Enum):
    CALLS = "CALLS"
    IMPORTS = "IMPORTS"
    CONTAINS = "CONTAINS"
    EXPLOITS = "EXPLOITS"
    OWNS = "OWNS"
    EXPOSES = "EXPOSES"
    # Phase D1: connects a TEAM or OWNER node to a FILE it is accountable for.
    RESPONSIBLE_FOR = "RESPONSIBLE_FOR"
    # Phase D2: connects a FINDING/VULNERABILITY node back to a TEAM or OWNER
    # node to record that risk was attributed.  Reverse complement of OWNS.
    RISK_ATTRIBUTED_TO = "RISK_ATTRIBUTED_TO"


class KnowledgeGraph:
    """
    Builds and analyzes the codebase structure and vulnerability paths.

    Attributes:
        graph:          The underlying ``networkx.DiGraph``.
        schema_version: Schema contract version stamped at creation time.
                        Use ``GraphValidator`` to validate nodes/edges against
                        the contract for this version.
    """

    def __init__(self) -> None:
        self.graph = nx.DiGraph()
        self.schema_version: str = GRAPH_SCHEMA_VERSION

    def add_node(self, node_id: str, node_type: NodeType, properties: dict[str, Any] | None = None) -> None:
        props = properties or {}
        props["type"] = node_type
        self.graph.add_node(node_id, **props)

    def add_edge(self, source_id: str, target_id: str, edge_type: EdgeType, properties: dict[str, Any] | None = None) -> None:
        props = properties or {}
        props["type"] = edge_type
        self.graph.add_edge(source_id, target_id, **props)

    def build_from_scan(self, scan_result: ScanResult) -> None:
        """Construct the graph from findings and the codebase."""
        # 1. Add Findings
        for finding in scan_result.findings:
            node_type = NodeType.VULNERABILITY
            if "SECRET" in finding.rule_id:
                node_type = NodeType.SECRET
            elif "DEP" in finding.rule_id:
                node_type = NodeType.DEPENDENCY

            self.add_node(
                finding.id,
                node_type,
                {
                    "title": finding.title,
                    "severity": finding.severity.value,
                    "rule_id": finding.rule_id,
                },
            )

            # Link finding to file
            if finding.location and finding.location.file_path:
                file_id = f"file:{finding.location.file_path}"
                self.add_node(file_id, NodeType.FILE, {"path": finding.location.file_path})
                self.add_edge(file_id, finding.id, EdgeType.CONTAINS)

        # Note: A deeper parser would add AST-level function call graphs here.
        # For this MVP layer, we link findings to their files.
        logger.debug(f"Graph built with {self.graph.number_of_nodes()} nodes and {self.graph.number_of_edges()} edges")

    def export_json(self) -> dict[str, Any]:
        """Export graph to JSON format."""
        return nx.node_link_data(self.graph)

    def export_mermaid(self) -> str:
        """Export graph to Mermaid.js syntax for visualization."""
        lines = ["graph TD"]
        for node_id, data in self.graph.nodes(data=True):
            node_type = data.get("type", "UNKNOWN")
            title = data.get("title") or data.get("path") or node_id
            # Clean title for mermaid
            clean_title = str(title).replace('"', "'").replace("\n", " ")
            lines.append(f'    {node_id}["{clean_title} ({node_type})"]')

        for u, v, data in self.graph.edges(data=True):
            edge_type = data.get("type", "RELATES")
            lines.append(f"    {u} -->|{edge_type}| {v}")

        return "\n".join(lines)

    def find_attack_paths(
        self,
        entry_points: list[str],
        *,
        cutoff: int = 15,
    ) -> list[list[str]]:
        """
        Find paths from entry points to vulnerabilities.

        .. deprecated::
            Production attack paths are produced by ``AttackPathBuilder`` via
            ``RiskStage``. This method is retained for legacy graph CLI only.

        Path enumeration is capped at *cutoff* hops (P0.4) to prevent
        unbounded ``all_simple_paths`` traversal on large graphs.
        """
        import warnings

        warnings.warn(
            "KnowledgeGraph.find_attack_paths() is deprecated; "
            "use RiskStage attack_paths from ScanService.",
            DeprecationWarning,
            stacklevel=2,
        )
        paths: list[list[str]] = []
        vuln_nodes = [
            n for n, d in self.graph.nodes(data=True)
            if d.get("type") in (NodeType.VULNERABILITY, NodeType.SECRET)
        ]

        for entry in entry_points:
            if entry not in self.graph:
                continue
            for vuln in vuln_nodes:
                if nx.has_path(self.graph, entry, vuln):
                    for path in nx.all_simple_paths(
                        self.graph, entry, vuln, cutoff=cutoff
                    ):
                        paths.append(path)
        return paths
