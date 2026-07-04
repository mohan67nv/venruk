"""Engineering Knowledge Graph query API (VPAS §34)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from venruk.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from venruk.workspace.models import EngineeringWorkspace

QueryKind = Literal["neighbors", "by_node_type", "related_findings", "summary"]


@dataclass(frozen=True)
class GraphQueryResult:
    query: str
    node_count: int
    edge_count: int
    nodes: tuple[dict[str, Any], ...]
    edges: tuple[dict[str, Any], ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "nodes": list(self.nodes),
            "edges": list(self.edges),
            "schema": "knowledge_graph_query/1.0",
        }


def build_graph_from_workspace(workspace: EngineeringWorkspace) -> KnowledgeGraph:
    graph = KnowledgeGraph()
    repo_id = workspace.repo_id or workspace.snapshot_id
    graph.add_node(repo_id, NodeType.REPOSITORY, {"repo_id": repo_id})
    for finding in workspace.findings:
        node_type = NodeType.VULNERABILITY
        rule_id = str(getattr(finding, "rule_id", ""))
        if "SECRET" in rule_id.upper():
            node_type = NodeType.SECRET
        elif "DEP" in rule_id.upper():
            node_type = NodeType.DEPENDENCY
        finding_id = str(getattr(finding, "id", rule_id))
        graph.add_node(
            finding_id,
            node_type,
            {
                "title": getattr(finding, "title", finding_id),
                "severity": getattr(getattr(finding, "severity", None), "value", "unknown"),
                "rule_id": rule_id,
            },
        )
        location = getattr(finding, "location", None)
        path = getattr(location, "file_path", None) if location else None
        if path:
            file_id = f"file:{path}"
            graph.add_node(file_id, NodeType.FILE, {"path": path})
            graph.add_edge(file_id, finding_id, EdgeType.CONTAINS)
            graph.add_edge(repo_id, file_id, EdgeType.CONTAINS)
    return graph


def query_knowledge_graph(
    workspace: EngineeringWorkspace,
    *,
    kind: QueryKind = "summary",
    node_type: str | None = None,
    node_id: str | None = None,
) -> GraphQueryResult:
    graph = build_graph_from_workspace(workspace)
    nx_graph = graph.graph
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    if kind == "summary":
        for node, data in nx_graph.nodes(data=True):
            nodes.append({"id": node, **{k: str(v) for k, v in data.items()}})
        for u, v, data in nx_graph.edges(data=True):
            edges.append({"source": u, "target": v, **{k: str(vv) for k, vv in data.items()}})
    elif kind == "by_node_type" and node_type:
        for node, data in nx_graph.nodes(data=True):
            if str(data.get("type")) == node_type:
                nodes.append({"id": node, **{k: str(v) for k, v in data.items()}})
    elif kind == "neighbors" and node_id:
        if node_id in nx_graph:
            nodes.append({"id": node_id, **{k: str(v) for k, v in nx_graph.nodes[node_id].items()}})
            for neighbor in nx_graph.neighbors(node_id):
                nodes.append({"id": neighbor, **{k: str(v) for k, v in nx_graph.nodes[neighbor].items()}})
                edges.append({"source": node_id, "target": neighbor})
    elif kind == "related_findings":
        for node, data in nx_graph.nodes(data=True):
            if data.get("type") in (NodeType.VULNERABILITY, NodeType.SECRET, NodeType.DEPENDENCY):
                nodes.append({"id": node, **{k: str(v) for k, v in data.items()}})

    return GraphQueryResult(
        query=kind,
        node_count=len(nodes),
        edge_count=len(edges),
        nodes=tuple(nodes),
        edges=tuple(edges),
    )
