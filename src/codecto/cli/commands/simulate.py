import json
from pathlib import Path

import typer
from rich.console import Console
from rich.tree import Tree

from codecto.core.cache import CacheManager
from codecto.intelligence.graph import KnowledgeGraph
from codecto.intelligence.simulation import AttackSimulationEngine

console = Console()

def run_blast_radius(
    source_type: str = typer.Argument(..., help="The type of source (e.g. finding, service, file, dependency)"),
    source_id: str = typer.Argument(..., help="The ID or Name to simulate."),
    format: str = typer.Option("tree", "--format", "-f", help="Output format: tree, mermaid, json, graph")
):
    """
    Run an Attack Simulation to determine the Blast Radius of a compromised component.
    """
    # Initialize cache to get latest findings
    cache = CacheManager(Path("."))
    
    # Rebuild graph from cached findings
    graph = KnowledgeGraph()
    cached_files = cache._cache_data.get("files", {})
    
    # Manually populate the MVP graph from cache (similar to orchestrator)
    for fp, info in cached_files.items():
        if "findings" in info:
            for f_dict in info["findings"]:
                # Reconstruct finding-like dict structure
                from codecto.core.models import Finding, FindingCategory, Severity, Location, ConfidenceLevel
                # Quick mapping just for the graph
                try:
                    f = Finding(
                        id=f_dict.get("id", "unknown"),
                        title=f_dict.get("title", "Unknown"),
                        description=f_dict.get("description", ""),
                        severity=Severity(f_dict.get("severity", "MEDIUM")),
                        category=FindingCategory.SECURITY,
                        confidence=ConfidenceLevel.HIGH,
                        location=Location(file_path=f_dict.get("file_path", fp), start_line=1, end_line=1),
                        rule_id=f_dict.get("rule_id", "unknown"),
                        scanner="cache"
                    )
                    
                    # We can use the graph builder's logic here, but let's manually add to match our engine
                    from codecto.intelligence.graph import NodeType, EdgeType
                    node_type = NodeType.VULNERABILITY
                    if "SECRET" in f.rule_id: node_type = NodeType.SECRET
                    elif "DEP" in f.rule_id: node_type = NodeType.DEPENDENCY
                    
                    graph.add_node(f.id, node_type, {"title": f.title, "severity": f.severity.value, "rule_id": f.rule_id})
                    
                    file_id = f"file:{fp}"
                    graph.add_node(file_id, NodeType.FILE, {"path": fp})
                    graph.add_edge(file_id, f.id, EdgeType.CONTAINS)
                except Exception:
                    pass

    engine = AttackSimulationEngine(graph)
    
    try:
        result = engine.calculate_blast_radius(source_type, source_id)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)

    if format == "json":
        console.print_json(json.dumps(result))
    elif format == "mermaid":
        print("graph TD")
        target_clean = str(result['target_title']).replace('"', "'").replace("\n", " ")
        print(f"    Target[\"{target_clean}\"]")
        for aff in result['affected']:
            aff_clean = str(aff).replace('"', "'").replace("\n", " ")
            print(f"    Target --> |Affects| Aff[\"{aff_clean}\"]")
    elif format == "graph":
        console.print("[bold cyan]Future Output Format:[/bold cyan] Interactive Graph dashboard feed.")
        console.print_json(json.dumps(result))
    else:
        # Default Tree view
        color = "red" if result['risk_level'] == "Critical" else "yellow" if result['risk_level'] == "High" else "blue"
        console.print(f"\n[bold {color}]{result['target_title']} Compromised[/bold {color}]\n")
        
        tree = Tree("Affected Components:")
        for aff in result['affected']:
            tree.add(f"[white]{aff}[/white]")
            
        console.print(tree)
        console.print("\n[bold]Risk Analysis:[/bold]")
        console.print(f"  Risk Level:       [{color}]{result['risk_level']}[/{color}] (Score: {result['risk_score']})")
        console.print(f"  Business Impact:  {result['business_impact']}")
        console.print(f"  PII Impact:       {result['pii_impact']}")
        console.print(f"  Financial Impact: {result['financial_impact']}")
        
        if result['exploitability'].get('is_exploitable'):
            console.print(f"  [bold red]Exploitability:[/bold red] High ({', '.join(result['exploitability'].get('factors', []))})")
            
        console.print(f"\n[bold]Ownership:[/bold] {result['ownership'].get('team')} ({result['ownership'].get('author')})\n")
