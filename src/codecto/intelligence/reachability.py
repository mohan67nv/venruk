import networkx as nx
from typing import Any

from codecto.intelligence.graph import KnowledgeGraph, NodeType, EdgeType

class ReachabilityEngine:
    """
    Determines if a vulnerability is reachable from an external entry point (e.g., API Route).
    """

    def __init__(self, graph: KnowledgeGraph):
        self.kg = graph
        self.graph = graph.graph

    def is_reachable(self, finding_id: str) -> bool:
        """
        Checks if there is a path from any API node to the given finding_id.
        """
        if finding_id not in self.graph:
            return False

        # Find all API nodes (entry points)
        api_nodes = [n for n, d in self.graph.nodes(data=True) if d.get("type") == NodeType.API]
        
        # If there are no API nodes, we fallback to checking if it's reachable from ANY function
        # This is a heuristic if the project isn't a web service
        if not api_nodes:
            # We consider it reachable if it's in a function that is called by another function
            for pred in self.graph.predecessors(finding_id):
                if self.graph.nodes[pred].get("type") == NodeType.FUNCTION:
                    # Are there calls to this function?
                    if len(list(self.graph.predecessors(pred))) > 0:
                        return True
            return False

        # Check if any API route can reach the finding
        for api in api_nodes:
            if nx.has_path(self.graph, api, finding_id):
                return True
                
        return False

    def get_attack_paths(self, finding_id: str) -> list[list[str]]:
        """
        Returns all paths from entry points to the finding.
        """
        if finding_id not in self.graph:
            return []

        api_nodes = [n for n, d in self.graph.nodes(data=True) if d.get("type") == NodeType.API]
        paths = []
        
        for api in api_nodes:
            if nx.has_path(self.graph, api, finding_id):
                for path in nx.all_simple_paths(self.graph, api, finding_id):
                    paths.append(path)
                    
        return paths
