"""
Owner command.

Shows the ownership deep dive for a specific finding.
"""

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from codecto.core.orchestrator import Orchestrator

app = typer.Typer(help="Inspect ownership for a specific finding.", name="owner")
console = Console()

@app.callback(invoke_without_command=True)
def main(
    finding_id: str = typer.Argument(..., help="The ID of the finding to inspect (e.g., SEC-123)"),
) -> None:
    """Deep dive into the ownership and risk attribution of a specific finding."""
    # We will run a quick scan to get the findings and ownership info
    # In a real app, we'd query the central graph or a database
    
    with console.status(f"[bold cyan]Resolving ownership for {finding_id}..."):
        orchestrator = Orchestrator()
        # We run a quick scan to build the graph
        result = orchestrator.run()
        
    finding = next((f for f in result.findings if f.id == finding_id), None)
    
    if not finding:
        console.print(f"[bold red]Error:[/] Finding '{finding_id}' not found.")
        raise typer.Exit(1)
        
    # Get Risk Attribution
    risk_attr = result.metadata.get("risk_attribution", {})
    owner = finding.owner or "Unknown"
    owner_risk = risk_attr.get(owner, {})
    
    # Build Display
    table = Table(title=f"Organizational Intelligence: {finding_id}", show_header=False, padding=(0, 2))
    table.add_column("Key", style="cyan")
    table.add_column("Value", style="white")
    
    table.add_row("Finding", finding.title)
    table.add_row("Location", finding.location.short)
    table.add_row("Rule ID", finding.rule_id)
    table.add_row("Severity", f"{finding.severity.emoji} {finding.severity.value.upper()}")
    table.add_row("", "")
    table.add_row("[bold yellow]Ownership Data[/]", "")
    table.add_row("Resolved Owner", f"[bold green]{owner}[/]")
    table.add_row("Resolution Method", finding.metadata.get("ownership_resolution_method", "Unknown"))
    table.add_row("", "")
    table.add_row("[bold yellow]Owner Risk Profile[/]", "")
    table.add_row("Total Findings", str(owner_risk.get("total_findings", 0)))
    table.add_row("Risk Score", f"{owner_risk.get('risk_score', 0):.1f}")
    table.add_row("Blast Radius Impact", f"{owner_risk.get('blast_radius_services', 0)} down-stream services")
    
    console.print()
    console.print(Panel(table, border_style="blue"))
    console.print()

# Alias ownership to owner
ownership_app = typer.Typer(help="Alias for 'owner'", name="ownership")

@ownership_app.callback(invoke_without_command=True)
def ownership(finding_id: str = typer.Argument(...)):
    """Alias for 'owner' command."""
    main(finding_id)
