"""
Risk Attribution Engine.

Calculates cumulative organizational risk by aggregating Finding severity
and Blast Radius from the Reachability Engine.
"""

from codecto.core.models import Finding, Severity
from codecto.intelligence.graph import KnowledgeGraph, NodeType
from codecto.utils.logger import get_logger

logger = get_logger(__name__)

class RiskAttributionEngine:
    def __init__(self, graph: KnowledgeGraph):
        self.graph = graph

    def calculate_risk(self, findings: list[Finding]) -> dict[str, dict]:
        """
        Aggregate risk by owner.
        Returns a mapping of:
        {
            "OwnerName": {
                "critical": int,
                "high": int,
                "medium": int,
                "low": int,
                "total_findings": int,
                "risk_score": float,
                "blast_radius_services": int
            }
        }
        """
        attribution = {}

        for finding in findings:
            owner = finding.owner or "Unknown"
            
            if owner not in attribution:
                attribution[owner] = {
                    "critical": 0,
                    "high": 0,
                    "medium": 0,
                    "low": 0,
                    "info": 0,
                    "total_findings": 0,
                    "risk_score": 0.0,
                    "blast_radius_services": 0
                }
                
            attribution[owner][finding.severity.value] += 1
            attribution[owner]["total_findings"] += 1
            attribution[owner]["risk_score"] += finding.severity.weight
            
            # Very basic blast radius aggregation from the graph
            # In a real app, this would use a full paths search
            if self.graph.graph.has_node(finding.id):
                # How many outgoing edges (downstream impact)
                out_edges = list(self.graph.graph.out_edges(finding.id))
                attribution[owner]["blast_radius_services"] += len(out_edges)

        return attribution
