import typer
from pathlib import Path
from rich.console import Console
from rich.tree import Tree
from rich.panel import Panel

from codecto.core.orchestrator import Orchestrator
from codecto.intelligence.graph import NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.intelligence.reachability import ReachabilityEngine

app = typer.Typer(help="Visualize the execution path an attacker could take to reach a vulnerability")
console = Console()

@app.command("run")
def run_attack_path(
    finding_id: str = typer.Argument(..., help="The Vulnerability ID to calculate the attack path for.")
):
    """
    Shows how an external attacker can chain nodes to reach a specific vulnerability.
    Uses the ReachabilityEngine to trace through the AST Knowledge Graph.
    """
    root_dir = Path(".")
    orchestrator = Orchestrator(root_path=root_dir.resolve())
    
    console.print(f"[dim]Scanning codebase and building Knowledge Graph...[/dim]")
    result = orchestrator.run()
    
    # Resolve finding_id: accepts exact node ID, rule_id, or alias.
    # GraphIdResolver.resolve() tries exact match → rule_id scan → alias scan.
    resolver = GraphIdResolver(orchestrator.graph)
    target_node = resolver.resolve(finding_id) or finding_id

    if target_node not in orchestrator.graph.graph:
        console.print(f"[bold red]Error:[/bold red] Finding '{finding_id}' not found in the Knowledge Graph.")
        raise typer.Exit(1)
        
    vuln_data = orchestrator.graph.graph.nodes[target_node]
    vuln_title = vuln_data.get("title", finding_id)

    engine = ReachabilityEngine(orchestrator.graph)
    paths = engine.get_attack_paths(target_node)
    
    if not paths:
        console.print(Panel(
            f"[bold yellow]No Direct Attack Path Found[/bold yellow]\n\n"
            f"Vulnerability [bold]{vuln_title}[/bold] exists in the graph, but the Reachability Engine "
            f"could not find a direct execution path from any known API entry points.",
            title="Analysis Complete"
        ))
        
        # Build a small local tree just showing what calls the function
        tree = Tree(f"❓ Unknown Entry Point")
        
        for pred in orchestrator.graph.graph.predecessors(target_node):
            pred_data = orchestrator.graph.graph.nodes[pred]
            pred_title = pred_data.get("title", pred)
            pred_type = pred_data.get("type", "Unknown").name if hasattr(pred_data.get("type"), "name") else "Node"
            
            node = tree.add(f"[{pred_type}] [cyan]{pred_title}[/cyan]")
            node.add(f"🔥 [bold red]{vuln_title}[/bold red]")
            break
            
        console.print(tree)
        return
        
    console.print(f"\n[bold red]🧨 Attack Paths for: {vuln_title}[/bold red]\n")
    
    # Draw trees for each path
    for i, path in enumerate(paths, 1):
        console.print(f"[bold]Path #{i}:[/bold]")
        
        # Start at Internet
        root_tree = Tree("🌐 Internet / External Attacker")
        current_node = root_tree
        
        for idx, node_id in enumerate(path):
            n_data = orchestrator.graph.graph.nodes[node_id]
            title = n_data.get("title", node_id)
            n_type = n_data.get("type")
            
            type_str = n_type.name if hasattr(n_type, "name") else str(n_type)
            
            if idx == len(path) - 1:
                # The vulnerability itself
                current_node = current_node.add(f"🔥 [bold red]{title}[/bold red]")
            elif type_str == "API":
                current_node = current_node.add(f"🚪 [bold green]API Route:[/bold green] [cyan]{title}[/cyan]")
            elif type_str == "FUNCTION":
                current_node = current_node.add(f"⚙️  [bold yellow]Function:[/bold yellow] [cyan]{title}[/cyan]")
            elif type_str == "CLASS":
                current_node = current_node.add(f"📦 [bold magenta]Class:[/bold magenta] [cyan]{title}[/cyan]")
            else:
                current_node = current_node.add(f"📄 [{type_str}] [cyan]{title}[/cyan]")
                
        console.print(root_tree)
        console.print()
