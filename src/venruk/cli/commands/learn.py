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
    console.print(f"  Lessons:    {summary.lessons_new} new, {summary.lessons_retired} retired")
    console.print(f"  Total patterns: {payload['pattern_count']}")
    if payload.get("lesson_count"):
        console.print(f"  Active lessons: {payload['lesson_count']}")


@app.command(name="organization")
def organization(
    path: Path = typer.Argument(Path("."), help="Project directory"),
    organization: str = typer.Option("default", "--org", help="Organization scope"),
) -> None:
    """Render organization learning summary and engineering wisdom."""
    _require_learning()
    print_banner()
    console.print("[bold cyan]OLP — Organization Learning Summary[/bold cyan]\n")

    from venruk.product.learning import get_learning_service

    root = path.resolve()
    service = get_learning_service(project_root=root)
    payload = service.organization_report(organization=organization)

    console.print(f"[green]Organization: {payload['organization']}[/green]")
    console.print("\n[bold]Most Common Problems[/bold]")
    for item in payload.get("most_common_problems", [])[:5]:
        console.print(f"  • {item.get('statement', '')[:80]}")

    console.print("\n[bold]Engineering Wisdom[/bold]")
    wisdom = payload.get("engineering_wisdom", [])
    if not wisdom:
        console.print("  [dim]No active lessons yet (enable product.learning.wisdom).[/dim]")
    for lesson in wisdom[:10]:
        console.print(
            f"  • [{lesson.get('category', 'general')}] "
            f"{lesson.get('statement', '')[:100]}"
        )

    progress = payload.get("learning_progress", {})
    latest = progress.get("latest_run")
    if latest:
        console.print(f"\n[bold]Learning Progress[/bold]")
        console.print(f"  Last run:     {latest.get('run_id', '')}")
        console.print(f"  Outcomes:     {progress.get('outcome_count', 0)}")
        console.print(f"  Patterns:     {progress.get('pattern_count', 0)}")
