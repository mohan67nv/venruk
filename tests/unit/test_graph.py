import networkx as nx

from codecto.core.models import ConfidenceLevel, Finding, FindingCategory, Location, ScanResult, Severity
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType

def test_graph_construction():
    kg = KnowledgeGraph()
    assert isinstance(kg.graph, nx.DiGraph)

def test_build_from_scan():
    kg = KnowledgeGraph()
    finding1 = Finding(
        id="TEST-001",
        title="Test Finding",
        description="A test finding.",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.MEDIUM,
        rule_id="SAST-TEST-001",
        scanner="sast",
        location=Location(file_path="src/main.py", start_line=10, end_line=11),
    )
    scan_result = ScanResult(
        project_name="test",
        timestamp=100.0,
        findings=[finding1],
    )
    
    kg.build_from_scan(scan_result)
    
    assert kg.graph.number_of_nodes() == 2 # 1 finding + 1 file
    assert kg.graph.number_of_edges() == 1 # file -> finding
    
    assert "TEST-001" in kg.graph
    assert kg.graph.nodes["TEST-001"]["type"] == NodeType.VULNERABILITY
    
    assert "file:src/main.py" in kg.graph
    assert kg.graph.nodes["file:src/main.py"]["type"] == NodeType.FILE

def test_find_attack_paths():
    kg = KnowledgeGraph()
    kg.add_node("entry", NodeType.FUNCTION)
    kg.add_node("vuln_func", NodeType.FUNCTION)
    kg.add_node("VULN-001", NodeType.VULNERABILITY)
    
    kg.add_edge("entry", "vuln_func", EdgeType.CALLS)
    kg.add_edge("vuln_func", "VULN-001", EdgeType.CONTAINS)
    
    paths = kg.find_attack_paths(["entry"])
    assert len(paths) == 1
    assert paths[0] == ["entry", "vuln_func", "VULN-001"]

def test_find_attack_paths_unreachable():
    kg = KnowledgeGraph()
    kg.add_node("entry", NodeType.FUNCTION)
    kg.add_node("vuln_func", NodeType.FUNCTION) # Not called by entry
    kg.add_node("VULN-001", NodeType.VULNERABILITY)
    
    kg.add_edge("vuln_func", "VULN-001", EdgeType.CONTAINS)
    
    paths = kg.find_attack_paths(["entry"])
    assert len(paths) == 0
