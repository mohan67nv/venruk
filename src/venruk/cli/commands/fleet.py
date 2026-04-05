"""Fleet governance commands (Gen2)."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from venruk.core.config import load_config
from venruk.fabric.descriptor import RepositoryDescriptor
from venruk.fabric.fabric import EngineeringIntelligenceFabric
from venruk.fleet.persistence import default_registry_path, save_fleet_registry

app = typer.Typer(help="Fleet governance (Organization profile)")
console = Console()


@app.command("register")
def register_repo(
    path: Path = typer.Argument(Path("."), help="Repository root to register."),
    repo_id: str | None = typer.Option(None, "--repo-id", help="Override repository ID."),
    owner: str = typer.Option("", "--owner", help="Owning team or individual."),
    domain: str = typer.Option("", "--domain", help="Business domain."),
) -> None:
    """Register a repository in the local fleet registry."""
    config = load_config(path)
    registry_path = Path(
        config.deployment.fleet_registry_path or default_registry_path(path)
    )
    rid = repo_id or path.resolve().name
    descriptor = RepositoryDescriptor.build(
        repo_id=rid,
        display_name=rid,
        repo_path=str(path.resolve()),
        owner=owner,
        domain=domain,
    )
    if registry_path.exists():
        from venruk.fleet.persistence import load_fleet_registry

        fabric = load_fleet_registry(registry_path)
    else:
        fabric = EngineeringIntelligenceFabric()
    fabric.register_repository(descriptor)
    save_fleet_registry(fabric, registry_path)
    console.print(f"[green]Registered[/green] {rid} → {registry_path}")


@app.command("list")
def list_repos(
    path: Path = typer.Argument(Path("."), help="Project with fleet registry."),
) -> None:
    """List repositories in the fleet registry."""
    config = load_config(path)
    registry_path = Path(
        config.deployment.fleet_registry_path or default_registry_path(path)
    )
    if not registry_path.exists():
        console.print("[yellow]No fleet registry. Run `venruk fleet register` first.[/yellow]")
        raise typer.Exit(1)
    from venruk.fleet.persistence import load_fleet_registry

    fabric = load_fleet_registry(registry_path)
    table = Table(title="Fleet Repositories")
    table.add_column("Repo ID")
    table.add_column("Status")
    table.add_column("Owner")
    table.add_column("Last Scan")
    for desc in fabric.repositories():
        last = str(desc.last_scan) if desc.last_scan else "—"
        status = desc.status.value if hasattr(desc.status, "value") else str(desc.status)
        table.add_row(desc.repo_id, status, desc.owner or "—", last)
    console.print(table)


@app.command("staleness")
def fleet_staleness(
    path: Path = typer.Argument(Path("."), help="Project with fleet registry."),
    days: int = typer.Option(30, "--days", help="Staleness threshold in days."),
) -> None:
    """List repositories not scanned within the threshold."""
    config = load_config(path)
    registry_path = Path(
        config.deployment.fleet_registry_path or default_registry_path(path)
    )
    if not registry_path.exists():
        console.print("[yellow]No fleet registry.[/yellow]")
        raise typer.Exit(1)
    from venruk.fleet.persistence import load_fleet_registry

    fabric = load_fleet_registry(registry_path)
    stale = fabric.stale_repositories(days=days)
    if not stale:
        console.print(f"[green]No repos stale beyond {days} days.[/green]")
        return
    for desc in stale:
        console.print(f"[red]STALE[/red] {desc.repo_id} (owner: {desc.owner or 'unknown'})")
