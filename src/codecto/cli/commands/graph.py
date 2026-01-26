import json
from pathlib import Path

import typer
from rich.console import Console

from codecto.core.config import load_config
from codecto.core.orchestrator import Orchestrator
from codecto.intelligence.graph import KnowledgeGraph

console = Console()

def run_graph(
    path: Path = typer.Argument(Path("."), help="Project directory to scan and graph."),
    output: Path = typer.Option(Path("codecto-graph.json"), "--output", "-o", help="Output file path."),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json or mermaid"),
):
    """
    Generate a Knowledge Graph of the codebase and its vulnerabilities.
    """
    console.print(f"[bold blue]Building CodeCTO Knowledge Graph for {path}...[/bold blue]")

    config = load_config(path)
    orchestrator = Orchestrator(root_path=path, config=config)

    # We need to run a scan first to get findings
    with console.status("[dim]Scanning codebase...[/dim]"):
        scan_result = orchestrator.run()

    console.print(f"✅ Scan complete. Found {len(scan_result.findings)} vulnerabilities.")

    # Build the graph
    with console.status("[dim]Constructing Knowledge Graph...[/dim]"):
        kg = KnowledgeGraph()
        kg.build_from_scan(scan_result)

    # Export
    if format.lower() == "mermaid":
        mermaid_data = kg.export_mermaid()
        output.write_text(mermaid_data)
        console.print(f"✅ Mermaid graph exported to [bold green]{output}[/bold green]")
    else:
        json_data = kg.export_json()
        output.write_text(json.dumps(json_data, indent=2))
        console.print(f"✅ JSON graph exported to [bold green]{output}[/bold green]")

def run_merge_graphs(
    graphs: list[Path] = typer.Argument(..., help="Paths to JSON graph files to merge."),
    output: Path = typer.Option(Path("merged-graph.json"), "--output", "-o", help="Output merged graph file."),
):
    """
    Merge multiple repository Knowledge Graphs into a single Organization Graph.
    """
    import networkx as nx
    from networkx.readwrite import json_graph
    
    console.print(f"[bold blue]Merging {len(graphs)} Knowledge Graphs...[/bold blue]")
    
    merged = nx.DiGraph()
    for graph_path in graphs:
        if not graph_path.exists():
            console.print(f"[yellow]Warning: {graph_path} not found, skipping.[/yellow]")
            continue
            
        try:
            data = json.loads(graph_path.read_text())
            g = json_graph.node_link_graph(data)
            merged = nx.compose(merged, g)
            console.print(f"Merged: {graph_path}")
        except Exception as e:
            console.print(f"[red]Failed to merge {graph_path}: {e}[/red]")
            
    out_data = json_graph.node_link_data(merged)
    output.write_text(json.dumps(out_data, indent=2))
    console.print(f"✅ Merged JSON graph exported to [bold green]{output}[/bold green]")
    console.print(f"Total Nodes: {merged.number_of_nodes()} | Total Edges: {merged.number_of_edges()}")

