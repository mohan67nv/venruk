import typer
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from codecto.core.orchestrator import Orchestrator
from codecto.intelligence.tech_debt import TechDebtPredictor

app = typer.Typer(help="Predict architectural decay and technical debt")
console = Console()

@app.command("run")
def tech_debt():
    """
    Analyzes the Knowledge Graph to identify God Classes, High-Risk Chokepoints, and Coupling Scores.
    """
    root_dir = Path(".")
    orchestrator = Orchestrator(root_path=root_dir.resolve())
    
    console.print("[dim]Scanning codebase and building Knowledge Graph...[/dim]")
    orchestrator.run()
    
    console.print("[dim]Running Technical Debt Predictor...[/dim]")
    predictor = TechDebtPredictor(orchestrator.graph)
    report = predictor.predict()
    
    console.print("\n[bold magenta]🏗️ Technical Debt & Architecture Report[/bold magenta]\n")
    
    console.print(f"**Average System Coupling Score:** {report.average_coupling} dependencies per node\n")
    
    if report.god_classes:
        table = Table(title="God Classes (High Complexity/Coupling)", show_header=True, header_style="bold red")
        table.add_column("Type")
        table.add_column("Name")
        table.add_column("Outbound Calls")
        table.add_column("Inbound Deps")
        
        for gc in report.god_classes:
            table.add_row(gc["type"], gc["title"], str(gc["out_degree"]), str(gc["in_degree"]))
            
        console.print(table)
    else:
        console.print("[green]✅ No God Classes detected.[/green]")
        
    console.print()
    
    if report.chokepoints:
        table = Table(title="High-Risk Chokepoints (Vulnerable + Highly Depended On)", show_header=True, header_style="bold yellow")
        table.add_column("Type")
        table.add_column("Name")
        table.add_column("Vulnerability")
        table.add_column("Blast Radius (Dependents)")
        
        for cp in report.chokepoints:
            table.add_row(cp["type"], cp["title"], str(cp["vulnerability"]), str(cp["blast_radius"]))
            
        console.print(table)
    else:
        console.print("[green]✅ No High-Risk Chokepoints detected.[/green]")
        
    console.print("\n[dim]Tip: Refactor God Classes to reduce Coupling Score and isolate High-Risk Chokepoints.[/dim]")
