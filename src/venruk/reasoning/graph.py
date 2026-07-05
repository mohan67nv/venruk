"""ENG-0205 — Reasoning Graph (canonical module)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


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


def build_reasoning_graph_context(graph_data: dict[str, Any] | None) -> ReasoningGraphContext:
    """Build reasoning graph context from intelligence-provided knowledge graph data."""
    if not graph_data:
        return ReasoningGraphContext(
            query="",
            node_count=0,
            edge_count=0,
            hotspot_nodes=(),
            related_findings=(),
        )
    finding_ids: list[str] = []
    file_nodes: list[str] = []
    for node in graph_data.get("nodes") or ():
        if not isinstance(node, dict):
            continue
        node_id = str(node.get("id", ""))
        node_type = str(node.get("node_type", "")).lower()
        if "vulnerability" in node_type or "secret" in node_type or "dependency" in node_type:
            finding_ids.append(node_id)
        elif "file" in node_type:
            file_nodes.append(node_id)
    return ReasoningGraphContext(
        query=str(graph_data.get("query", "")),
        node_count=int(graph_data.get("node_count", 0) or 0),
        edge_count=int(graph_data.get("edge_count", 0) or 0),
        hotspot_nodes=tuple(file_nodes[:5]),
        related_findings=tuple(finding_ids[:10]),
    )
