import networkx as nx
from typing import Any
from codecto.intelligence.graph import KnowledgeGraph, NodeType, EdgeType
from codecto.intelligence.exploitability import ExploitabilityEngine
from codecto.intelligence.ownership import OwnershipEngine
from pathlib import Path

class AttackSimulationEngine:
    """
    Simulates the blast radius of a compromised node (file, service, or vulnerability).
    """

    def __init__(self, graph: KnowledgeGraph):
        self.kg = graph
        self.graph = graph.graph
        self.exploitability_engine = ExploitabilityEngine(graph)
        # Using a dummy path for MVP, ideally passed in
        self.ownership_engine = OwnershipEngine(Path("."))

    def calculate_blast_radius(self, source_type: str, source_id: str) -> dict[str, Any]:
        """
        Calculates the blast radius.
        Returns a structured dictionary representing the compromised tree.
        """
        # Find the target node by exact ID or partial match
        start_node = None
        
        # If source_type is "finding", we look for the vulnerability
        if source_type == "finding":
            if source_id in self.graph:
                start_node = source_id
        else:
            # If source_type is "service", "file", "dependency", etc.
            for n, d in self.graph.nodes(data=True):
                path = str(d.get("path", "")).lower()
                title = str(d.get("title", "")).lower()
                if source_id.lower() in path or source_id.lower() in title or source_id.lower() in n.lower():
                    start_node = n
                    break

        if not start_node:
            raise ValueError(f"Target '{source_type}:{source_id}' not found in the Knowledge Graph.")

        # For blast radius, we want to find all nodes reachable FROM the start_node.
        # However, our MVP graph often uses FILE -> CONTAINS -> VULN
        # If the start_node is a VULN, the blast radius is the FILE that contains it.
        # If start_node is a FILE, the blast radius is other FILEs that IMPORT it.
        # Since we use directed graphs, let's do a weakly connected traversal
        # or use undirected neighbors for an MVP "affected components" list.
        
        # We will use an undirected version to find the immediate blast radius cluster
        undirected_graph = self.graph.to_undirected()
        
        # Get nodes within a radius of 2
        radius = 2
        affected_nodes = nx.single_source_shortest_path_length(undirected_graph, start_node, cutoff=radius)
        
        # Build the tree structure for output
        affected = []
        risk_score = 0
        
        for n, dist in affected_nodes.items():
            if n == start_node:
                continue
            
            data = self.graph.nodes[n]
            node_type = data.get("type", "UNKNOWN")
            title = data.get("title") or data.get("path") or n
            
            # Simple risk calculation
            if node_type == NodeType.VULNERABILITY:
                sev = data.get("severity", "MEDIUM")
                if sev == "CRITICAL": risk_score += 10
                elif sev == "HIGH": risk_score += 7
                elif sev == "MEDIUM": risk_score += 4
                else: risk_score += 1
            else:
                risk_score += 2
                
            affected.append(title)
            
        # Get exploitability if it's a vulnerability
        exploitability = {"score": 0, "is_exploitable": False, "factors": []}
        if self.graph.nodes[start_node].get("type") in (NodeType.VULNERABILITY, NodeType.SECRET):
            exploitability = self.exploitability_engine.calculate_exploitability(start_node)
            
        # Get ownership info
        owner_info = {"team": "Unknown", "author": "Unknown"}
        if self.graph.nodes[start_node].get("type") == NodeType.FILE:
            owner_info = self.ownership_engine.get_owner(self.graph.nodes[start_node].get("path", ""))
            
        # Refined risk calculation
        business_impact = "High" if risk_score > 10 else "Low"
        pii_impact = "Yes" if any("user" in str(a).lower() or "auth" in str(a).lower() for a in affected) else "No"
        financial_impact = "High" if any("payment" in str(a).lower() or "billing" in str(a).lower() for a in affected) else "Low"

        # Apply Exploitability modifier
        if not exploitability["is_exploitable"]:
            risk_score = risk_score // 2  # Halve the risk if not easily exploitable

        risk_level = "Critical" if risk_score >= 15 else "High" if risk_score >= 8 else "Medium" if risk_score >= 3 else "Low"

        return {
            "target": start_node,
            "target_title": self.graph.nodes[start_node].get("title") or self.graph.nodes[start_node].get("path") or start_node,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "affected": list(set(affected)),
            "business_impact": business_impact,
            "pii_impact": pii_impact,
            "financial_impact": financial_impact,
            "exploitability": exploitability,
            "ownership": owner_info
        }
