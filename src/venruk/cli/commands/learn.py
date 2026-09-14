"""OLP CLI — ``venruk learn`` (program §13)."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from venruk.cli.output.console import print_banner, print_error
from venruk.product.feature_flags import is_product_enabled

app = typer.Typer(help="Organization Learning Program")
console = Console(stderr=True)


def _require_learning() -> None:
    if not is_product_enabled("product.learning"):
        print_error("Product capability 'product.learning' is disabled")
        raise typer.Exit(code=1)


@app.command(name="learn")
def learn(
    path: Path = typer.Argument(Path("."), help="Project directory"),
    organization: str = typer.Option("default", "--org", help="Organization scope"),
    window_days: int = typer.Option(90, "--window", help="Outcome window in days"),
) -> None:
    """Run organization learning — patterns from outcome history."""
    _require_learning()
    print_banner()
    console.print("[bold cyan]OLP — Organization Learning Run[/bold cyan]\n")

    from venruk.product.learning import get_learning_service

    root = path.resolve()
    service = get_learning_service(project_root=root)
    summary = service.run_learning(organization=organization, window_days=window_days)
    payload = service.learning_summary(organization=organization)

    console.print(f"[green]Run {summary.run_id}[/green]")
    console.print(f"  Session:    {summary.session_id}")
    console.print(f"  Outcomes:   {summary.outcomes_processed}")
    console.print(f"  Patterns:   {summary.patterns_new} new, {summary.patterns_updated} updated")
    console.print(f"  Memory Δ:   +{summary.memory_growth}")
    console.print(f"  Total patterns: {payload['pattern_count']}")
