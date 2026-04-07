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


@app.command("propose-recommendations")
def learning_propose_recommendations(
    path: Path = typer.Argument(Path("."), help="Project with fleet registry."),
    organization_id: str = typer.Option("default", "--org-id"),
    dry_run: bool = typer.Option(True, "--dry-run/--live", help="Propose only vs execute Jira."),
) -> None:
    """Export Gen2 recommendations → Gen5 propose → Jira (Phase 2B.7 / W-E4)."""
    from venruk.autonomous.engine import AutonomousEngine
    from venruk.fleet.persistence import default_registry_path, load_fleet_registry
    from venruk.integrations.jira import jira_ticket_executor
    from venruk.learning.fabric import LearningFabric

    root = path.resolve()
    registry_path = default_registry_path(root)
    if not registry_path.exists():
        console.print("[red]Fleet registry required.[/red]")
        raise typer.Exit(1)

    fabric = load_fleet_registry(registry_path)
    recs = fabric.organization_recommendations()
    if not recs:
        console.print("[yellow]No organization recommendations from Gen2.[/yellow]")
        raise typer.Exit(0)

    engine = AutonomousEngine()
    learning = LearningFabric()
    for rec in recs[:5]:
        title = getattr(rec, "title", "") or getattr(rec, "recommendation_type", "recommendation")
        rec_id = str(getattr(rec, "identity", "") or getattr(rec, "recommendation_type", title))
        action = engine.propose(
            "jira_ticket",
            description=f"Recommendation: {title}",
            evidence=(rec_id,),
            tenant_id=organization_id,
        )
        action = engine.approve(action, approver="learning-cli")
        if dry_run:
            console.print(f"[dim]Dry-run proposed:[/dim] {action.action_id} — {title}")
            continue
        outcome = engine.execute(action, jira_ticket_executor)
        learning.record_outcome(
            organization_id,
            rec_id,
            title,
            "adopted" if outcome.get("jira_key") else "ignored",
        )
        console.print(f"[green]Tracked:[/green] {title} → {outcome.get('jira_key', 'n/a')}")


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
