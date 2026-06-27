"""GA-9 Evidence Graph — traceability graph connecting all learning artifacts.

The EvidenceGraph is NOT a knowledge graph.
It is a traceability graph: every learning artifact references its evidence.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformArtifact, PlatformScope,
    PlatformProvenance, platform_version_for, generate_id,
)

EVIDENCE_VERSION: str = "evidence/1.0"


@dataclass(frozen=True)
class EvidenceNode(PlatformArtifact):
    """A node in the evidence traceability graph."""
    artifact_id: str = ""
    artifact_type: str = ""  # snapshot|pattern|trend|recommendation|outcome|health
    description: str = ""
    timestamp: Any = None


@dataclass(frozen=True)
class EvidenceEdge(PlatformArtifact):
    """A directed edge in the evidence graph: source → target."""
    source_id: str = ""
    target_id: str = ""
    relationship: str = ""  # "supports" | "derives_from" | "contradicts" | "extends"


@dataclass(frozen=True)
class EvidenceReference(PlatformArtifact):
    """A lightweight reference to an evidence node."""
    artifact_id: str = ""
    artifact_type: str = ""


@dataclass(frozen=True)
class EvidenceChain(PlatformResult):
    """A chain of evidence from a conclusion back to source snapshots."""
    conclusion_id: str = ""
    chain: tuple[EvidenceNode, ...] = ()
    depth: int = 0

    @property
    def root_evidence(self) -> tuple[EvidenceNode, ...]:
        """The leaf nodes (source snapshots) of the evidence chain."""
        return tuple(n for n in self.chain if n.artifact_type == "snapshot")


@dataclass(frozen=True)
class EvidenceSummary(PlatformResult):
    """Summary statistics for the evidence graph."""
    total_nodes: int = 0
    total_edges: int = 0
    nodes_by_type: dict[str, int] = field(default_factory=dict)


class EvidenceGraph:
    """Traceability graph connecting all learning artifacts.

    Allows any learning artifact (pattern, trend, recommendation) to be
    traced back to the specific snapshots that support it.
    """

    def __init__(self, organization_id: str) -> None:
        self._org_id = organization_id
        self._nodes: dict[str, EvidenceNode] = {}
        self._edges: list[EvidenceEdge] = []

    def add_node(self, artifact_id: str, artifact_type: str, description: str = "", timestamp: Any = None) -> EvidenceNode:
        node = EvidenceNode(
            identity=generate_id("evnode", artifact_id, artifact_type, scope=PlatformScope.ORGANIZATION),
            artifact_id=artifact_id, artifact_type=artifact_type,
            description=description, timestamp=timestamp,
        )
        self._nodes[artifact_id] = node
        return node

    def add_edge(self, source_id: str, target_id: str, relationship: str = "supports") -> EvidenceEdge:
        edge = EvidenceEdge(
            identity=generate_id("evedge", source_id, target_id, relationship, scope=PlatformScope.ORGANIZATION),
            source_id=source_id, target_id=target_id, relationship=relationship,
        )
        self._edges.append(edge)
        return edge

    def trace(self, artifact_id: str, max_depth: int = 5) -> EvidenceChain:
        """Trace evidence backward from a conclusion artifact."""
        visited: set[str] = set()
        chain: list[EvidenceNode] = []
        queue: list[tuple[str, int]] = [(artifact_id, 0)]
        while queue:
            curr_id, depth = queue.pop(0)
            if curr_id in visited or depth > max_depth:
                continue
            visited.add(curr_id)
            node = self._nodes.get(curr_id)
            if node:
                chain.append(node)
            for edge in self._edges:
                if edge.source_id == curr_id and edge.target_id not in visited:
                    queue.append((edge.target_id, depth + 1))
        vers = platform_version_for("learning", EVIDENCE_VERSION)
        return EvidenceChain(
            identity=generate_id("echain", artifact_id, scope=PlatformScope.ORGANIZATION),
            conclusion_id=artifact_id, chain=tuple(chain), depth=len(chain),
            version=vers, provenance=PlatformProvenance(engine_name="evidence", engine_version=EVIDENCE_VERSION),
        )

    def summary(self) -> EvidenceSummary:
        by_type: dict[str, int] = {}
        for node in self._nodes.values():
            by_type[node.artifact_type] = by_type.get(node.artifact_type, 0) + 1
        vers = platform_version_for("learning", EVIDENCE_VERSION)
        return EvidenceSummary(
            identity=generate_id("evsum", self._org_id, scope=PlatformScope.ORGANIZATION),
            total_nodes=len(self._nodes), total_edges=len(self._edges),
            nodes_by_type=by_type, version=vers,
            provenance=PlatformProvenance(engine_name="evidence", engine_version=EVIDENCE_VERSION),
        )