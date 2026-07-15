"""Engineering DNA and topology views for intelligence bundle enrichment."""
from __future__ import annotations

from collections import Counter
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


def derive_engineering_dna(workspace: EngineeringWorkspace) -> dict[str, Any]:
    repo = workspace.repository_summary
    severity_counts = Counter()
    for finding in workspace.findings:
        raw = getattr(getattr(finding, "severity", None), "value", finding.severity)
        severity_counts[str(raw).lower()] += 1
    return {
        "health_score": repo.overall_score,
        "grade": repo.grade,
        "risk_classification": workspace.health.risk_classification,
        "severity_profile": dict(severity_counts),
        "capability_signals": {
            "policy_results": len(workspace.policy_results),
            "blocked_recommendations": workspace.health.blocked_recommendations,
        },
        "schema": "engineering_dna/1.0",
    }


def derive_topology_view(workspace: EngineeringWorkspace) -> dict[str, Any]:
    file_nodes: dict[str, int] = {}
    for finding in workspace.findings:
        location = getattr(finding, "location", None)
        path = getattr(location, "file_path", None) if location else None
        if path:
            file_nodes[str(path)] = file_nodes.get(str(path), 0) + 1
    top_hotspots = sorted(file_nodes.items(), key=lambda item: item[1], reverse=True)[:10]
    return {
        "node_count": len(file_nodes),
        "edge_count": sum(file_nodes.values()),
        "hotspots": [{"path": path, "finding_count": count} for path, count in top_hotspots],
        "schema": "engineering_topology/1.0",
    }
