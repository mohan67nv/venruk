from codecto.intelligence.graph import KnowledgeGraph, NodeType, EdgeType
from codecto.intelligence.ast_builder import PythonGraphBuilder
from codecto.intelligence.reachability import ReachabilityEngine
from pathlib import Path

kg = KnowledgeGraph()
ast_b = PythonGraphBuilder(kg, Path("."))
ast_b.build()

# Manually insert a vulnerability node into examples/vulnerable_api.py
kg.add_node("vuln:1", NodeType.VULNERABILITY, {"title": "Test Vuln"})
kg.add_edge("func:examples/vulnerable_api.py:check_secret", "vuln:1", EdgeType.CONTAINS)

re = ReachabilityEngine(kg)
print("Is reachable?", re.is_reachable("vuln:1"))
print("Attack paths:", re.get_attack_paths("vuln:1"))

