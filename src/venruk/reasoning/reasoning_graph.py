"""ENG-0205 — Reasoning Graph consumer (Sprint 3)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.intelligence.knowledge_graph_query import GraphQueryResult, query_knowledge_graph
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class ReasoningGraphContext:
    """Graph slice used by reasoning engines for cross-finding context."""

    query: str
    node_count: int
    edge_count: int
    hotspot_nodes: tuple[str, ...]
    related_findings: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "hotspot_nodes": list(self.hotspot_nodes),
            "related_findings": list(self.related_findings),
            "schema": "reasoning_graph/1.0",
        }


def build_reasoning_graph(workspace: EngineeringWorkspace) -> ReasoningGraphContext:
    """Derive reasoning graph context from engineering knowledge graph."""
    result: GraphQueryResult = query_knowledge_graph(workspace, kind="summary")
    finding_ids: list[str] = []
    file_nodes: list[str] = []
    for node in result.nodes:
        node_id = str(node.get("id", ""))
        node_type = str(node.get("node_type", "")).lower()
        if "vulnerability" in node_type or "secret" in node_type or "dependency" in node_type:
            finding_ids.append(node_id)
        elif "file" in node_type:
            file_nodes.append(node_id)
    return ReasoningGraphContext(
        query=result.query,
        node_count=result.node_count,
        edge_count=result.edge_count,
        hotspot_nodes=tuple(file_nodes[:5]),
        related_findings=tuple(finding_ids[:10]),
    )
