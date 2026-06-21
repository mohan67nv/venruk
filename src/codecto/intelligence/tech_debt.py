import networkx as nx
from typing import Any
from dataclasses import dataclass

from codecto.intelligence.graph import KnowledgeGraph, NodeType, EdgeType

@dataclass
class TechDebtReport:
    god_classes: list[dict[str, Any]]
    chokepoints: list[dict[str, Any]]
    average_coupling: float

class TechDebtPredictor:
    """
    Analyzes the AST Knowledge Graph to predict architectural decay and technical debt.
    """
    def __init__(self, kg: KnowledgeGraph):
        self.kg = kg
        self.graph = kg.graph

    def predict(self) -> TechDebtReport:
        """Runs all tech debt heuristics and returns a summary report."""
        if self.graph.number_of_nodes() == 0:
            return TechDebtReport([], [], 0.0)

        return TechDebtReport(
            god_classes=self._find_god_classes(),
            chokepoints=self._find_risk_chokepoints(),
            average_coupling=self._calculate_coupling()
        )

    def _find_god_classes(self) -> list[dict[str, Any]]:
        """
        Identifies 'God Classes' or 'God Files' which have an excessively high out-degree (CALLS)
        or in-degree (are called by too many things).
        """
        god_nodes = []
        for node, data in self.graph.nodes(data=True):
            if data.get("type") in [NodeType.CLASS, NodeType.FILE, NodeType.FUNCTION]:
                # How many things does this node depend on?
                out_degree = len([v for u, v, k in self.graph.out_edges(node, data=True) if k.get("type") == EdgeType.CALLS])
                
                # How many things depend on this node?
                in_degree = len([u for u, v, k in self.graph.in_edges(node, data=True) if k.get("type") == EdgeType.CALLS])

                # Heuristic: More than 10 outbound calls or 15 inbound dependencies
                if out_degree > 10 or in_degree > 15:
                    god_nodes.append({
                        "id": node,
                        "title": data.get("title", node),
                        "type": data.get("type").name if hasattr(data.get("type"), "name") else str(data.get("type")),
                        "out_degree": out_degree,
                        "in_degree": in_degree,
                        "risk_score": (out_degree * 1.5) + in_degree
                    })

        # Sort by risk score descending
        return sorted(god_nodes, key=lambda x: x["risk_score"], reverse=True)[:5]

    def _find_risk_chokepoints(self) -> list[dict[str, Any]]:
        """
        Identifies highly depended-on nodes that ALSO contain vulnerabilities.
        These are critical technical debt items because fixing them impacts many dependents.
        """
        chokepoints = []
        
        # Find all vulnerabilities
        vuln_nodes = [n for n, d in self.graph.nodes(data=True) 
                      if d.get("type") in [NodeType.VULNERABILITY, NodeType.SECRET, NodeType.DEPENDENCY]]
                      
        for vuln in vuln_nodes:
            # Trace backwards to find the containing file/class/function
            for pred in self.graph.predecessors(vuln):
                pred_data = self.graph.nodes[pred]
                if pred_data.get("type") in [NodeType.CLASS, NodeType.FILE, NodeType.FUNCTION]:
                    # Check its blast radius (how many things call it)
                    # We can use Reachability Engine logic or just simple in-degree
                    in_degree = len(list(self.graph.predecessors(pred)))
                    
                    if in_degree > 0:
                        chokepoints.append({
                            "id": pred,
                            "title": pred_data.get("title", pred),
                            "type": pred_data.get("type").name if hasattr(pred_data.get("type"), "name") else str(pred_data.get("type")),
                            "vulnerability": self.graph.nodes[vuln].get("title", vuln),
                            "blast_radius": in_degree
                        })

        return sorted(chokepoints, key=lambda x: x["blast_radius"], reverse=True)[:5]

    def _calculate_coupling(self) -> float:
        """Calculates average outbound dependencies per function/class."""
        code_nodes = [n for n, d in self.graph.nodes(data=True) if d.get("type") in [NodeType.CLASS, NodeType.FUNCTION]]
        if not code_nodes:
            return 0.0
            
        total_edges = 0
        for node in code_nodes:
            total_edges += len([v for u, v, k in self.graph.out_edges(node, data=True) if k.get("type") == EdgeType.CALLS])
            
        return round(total_edges / len(code_nodes), 2)
