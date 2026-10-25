import json
from pathlib import Path

import typer
from rich.console import Console

from venruk.core.config import load_config
from venruk.core.orchestrator import Orchestrator
from venruk.intelligence.graph import KnowledgeGraph
from venruk.product.knowledge.diagram_generator import (
    PHASE1_DIAGRAM_KINDS,
    DiagramGenerator,
)

console = Console()


def run_graph(
    path: Path = typer.Argument(Path("."), help="Project directory to scan and graph."),
    output: Path = typer.Option(Path("venruk-graph.json"), "--output", "-o", help="Output file path."),
    format: str = typer.Option("json", "--format", "-f", help="Output format: json or mermaid"),
    kind: str | None = typer.Option(
        None,
        "--kind",
        help=f"Diagram kind for G-25 export: {', '.join(PHASE1_DIAGRAM_KINDS)}",
    ),
):
    """
    Generate a Knowledge Graph or G-25 DiagramSpec for the project.

    Without --kind: legacy KnowledgeGraph export (scan + vulnerability graph).
    With --kind: DiagramGenerator architecture/dependency/security lens (DG-07).
    """
    normalized_kind = kind.strip().lower() if kind else None
    if normalized_kind:
        if normalized_kind not in PHASE1_DIAGRAM_KINDS:
            raise typer.BadParameter(
                f"Unknown kind '{kind}'. Choose from: {', '.join(PHASE1_DIAGRAM_KINDS)}"
            )
        console.print(
            f"[bold blue]Building G-25 diagram ({normalized_kind}) for {path}...[/bold blue]"
        )
        generator = DiagramGenerator()
        spec = generator.generate(normalized_kind, project_root=path.resolve(), snapshot_id="cli")
        if format.lower() == "mermaid":
            output.write_text(spec.mermaid, encoding="utf-8")
            console.print(f"✅ Mermaid diagram exported to [bold green]{output}[/bold green]")
            return
        output.write_text(json.dumps(spec.to_dict(), indent=2), encoding="utf-8")
        console.print(f"✅ DiagramSpec JSON exported to [bold green]{output}[/bold green]")
        return

    console.print(f"[bold blue]Building Venruk Knowledge Graph for {path}...[/bold blue]")

    config = load_config(path)
    orchestrator = Orchestrator(root_path=path, config=config)

    with console.status("[dim]Scanning codebase...[/dim]"):
        scan_result = orchestrator.run()

    console.print(f"✅ Scan complete. Found {len(scan_result.findings)} vulnerabilities.")

    with console.status("[dim]Constructing Knowledge Graph...[/dim]"):
        kg = KnowledgeGraph()
        kg.build_from_scan(scan_result)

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
        except Exception as exc:
            console.print(f"[red]Failed to merge {graph_path}: {exc}[/red]")

    out_data = json_graph.node_link_data(merged)
    output.write_text(json.dumps(out_data, indent=2))
    console.print(f"✅ Merged JSON graph exported to [bold green]{output}[/bold green]")
    console.print(f"Total Nodes: {merged.number_of_nodes()} | Total Edges: {merged.number_of_edges()}")
