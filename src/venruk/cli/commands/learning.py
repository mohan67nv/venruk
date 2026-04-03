"""Gen3 Learning CLI — snapshots and trends (Phase 2B.5)."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(help="Engineering learning — Gen3 snapshots and trends")
console = Console()


@app.command("snapshot")
def learning_snapshot(
    path: Path = typer.Argument(Path("."), help="Project with fleet registry."),
    organization_id: str = typer.Option("default", "--org-id", help="Organization ID."),
) -> None:
    """Record org learning snapshot via Gen3 (requires fleet registry)."""
    from venruk.fleet.persistence import default_registry_path, load_fleet_registry
    from venruk.learning.fabric import LearningFabric

    registry_path = default_registry_path(path.resolve())
    if not registry_path.exists():
        console.print("[red]Fleet registry required. Run `venruk fleet register` first.[/red]")
        raise typer.Exit(1)

    fabric = load_fleet_registry(registry_path)
    learning = LearningFabric()
    ref = learning.snapshot_now(fabric, organization_id=organization_id)
    console.print(f"[green]Snapshot recorded:[/green] {ref}")


@app.command("trends")
def learning_trends(
    path: Path = typer.Argument(Path("."), help="Project root."),
    organization_id: str = typer.Option("default", "--org-id"),
) -> None:
    """Show learning trends from Gen3 (read-only)."""
    from venruk.learning.fabric import LearningFabric

    learning = LearningFabric()
    try:
        trends = learning.trends(organization_id)
        console.print(trends)
    except Exception as exc:
        console.print(f"[yellow]No trends available:[/yellow] {exc}")
