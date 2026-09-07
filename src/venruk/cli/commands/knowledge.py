"""EKPP CLI — ``venruk blueprint`` (program §13)."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from venruk.cli.output.console import print_banner, print_error
from venruk.product.feature_flags import is_product_enabled

app = typer.Typer(help="Engineering Knowledge Publishing")
console = Console(stderr=True)


def _require_knowledge() -> None:
    if not is_product_enabled("product.knowledge"):
        print_error("Product capability 'product.knowledge' is disabled")
        raise typer.Exit(code=1)


@app.command(name="blueprint")
def blueprint(
    kind: str = typer.Argument("architecture", help="Blueprint kind"),
    path: Path = typer.Argument(Path("."), help="Project directory"),
) -> None:
    """Generate an engineering blueprint from knowledge objects."""
    _require_knowledge()
    print_banner()
    console.print(f"[bold cyan]EKPP — {kind} blueprint[/bold cyan]\n")

    from venruk.product.knowledge import get_knowledge_service, template_kinds
    from venruk.workspace import create_workspace

    if kind not in template_kinds():
        print_error(f"Unknown blueprint kind: {kind}. Choose from: {', '.join(template_kinds())}")
        raise typer.Exit(code=1)

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    service = get_knowledge_service(project_root=root)
    try:
        bp = service.generate_blueprint(ws, kind)
    except ValueError as exc:
        print_error(str(exc))
        raise typer.Exit(code=1) from exc

    console.print(f"[green]Blueprint {bp.blueprint_id}[/green]")
    console.print(f"  Kind:      {bp.kind}")
    console.print(f"  Sections:  {len(bp.sections)}")
    console.print(f"  Diagrams:  {len(bp.diagrams)}")
    console.print(f"  Objects:   {len(bp.object_ids)}")
    console.print(f"  Hash:      {bp.content_hash[:16]}…")


@app.command(name="report")
def report(
    kind: str = typer.Argument("cto", help="Report kind"),
    path: Path = typer.Argument(Path("."), help="Project directory"),
) -> None:
    """Generate an engineering report (CTO, executive, technical-debt, …)."""
    _require_knowledge()
    print_banner()
    console.print(f"[bold cyan]EKPP — {kind} report[/bold cyan]\n")

    from venruk.product.knowledge import REPORT_KINDS, get_knowledge_service
    from venruk.workspace import create_workspace

    if kind not in REPORT_KINDS:
        print_error(f"Unknown report kind: {kind}. Choose from: {', '.join(REPORT_KINDS)}")
        raise typer.Exit(code=1)

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    service = get_knowledge_service(project_root=root)
    try:
        rpt = service.generate_report(ws, kind)
    except ValueError as exc:
        print_error(str(exc))
        raise typer.Exit(code=1) from exc

    console.print(f"[green]Report {rpt.report_id}[/green]")
    console.print(f"  Kind:      {rpt.kind}")
    console.print(f"  Audience:  {rpt.audience}")
    console.print(f"  Sections:  {len(rpt.sections)}")
    if rpt.narrative_refs:
        console.print(f"  Narrative: {', '.join(rpt.narrative_refs)}")


@app.command(name="passport")
def passport(
    path: Path = typer.Argument(Path("."), help="Project directory"),
) -> None:
    """Show the Engineering Passport for a repository."""
    _require_knowledge()
    print_banner()
    console.print("[bold cyan]EKPP — Engineering Passport[/bold cyan]\n")

    from venruk.product.knowledge import get_knowledge_service
    from venruk.workspace import create_workspace

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    pp = get_knowledge_service(project_root=root).get_passport(ws)

    console.print(f"[green]{pp.repo_id}[/green]")
    console.print(f"  Level:     {pp.identity.get('identity_level', 'n/a')}")
    console.print(f"  Grade:     {pp.identity.get('grade', 'n/a')}")
    console.print(f"  Timeline:  {len(pp.timeline)} entries")
    console.print(f"  Version:   {pp.version}")


@app.command(name="publish")
def publish(
    artifact_kind: str = typer.Argument(..., help="blueprint | report | passport"),
    artifact_id: str = typer.Argument(..., help="Artifact identifier"),
    path: Path = typer.Argument(Path("."), help="Project directory"),
    targets: str = typer.Option("markdown,html", help="Comma-separated publish targets"),
) -> None:
    """Publish a knowledge artifact to export targets (markdown, html, …)."""
    _require_knowledge()
    print_banner()
    console.print(f"[bold cyan]EKPP — publish {artifact_kind}[/bold cyan]\n")

    from venruk.product.knowledge import get_knowledge_service
    from venruk.workspace import create_workspace

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    target_tuple = tuple(t.strip() for t in targets.split(",") if t.strip())
    try:
        manifest = get_knowledge_service(project_root=root).publish(
            artifact_kind=artifact_kind,
            artifact_id=artifact_id,
            targets=target_tuple or None,
            publisher="cli",
            workspace=ws,
        )
    except (KeyError, ValueError, RuntimeError) as exc:
        print_error(str(exc))
        raise typer.Exit(code=1) from exc

    console.print(f"[green]Manifest {manifest.manifest_id}[/green]")
    console.print(f"  Targets:  {', '.join(manifest.targets)}")
    console.print(f"  Exports:  {len(manifest.exports)} file(s)")
    if manifest.failed_targets:
        console.print(f"  Failed:   {', '.join(manifest.failed_targets)}")


@app.command(name="sync")
def knowledge_sync(
    path: Path = typer.Argument(Path("."), help="Project directory"),
    force: bool = typer.Option(False, "--force", help="Run even if product.knowledge.sync is OFF"),
) -> None:
    """Force documentation sync — refreshes stale knowledge objects only."""
    _require_knowledge()
    print_banner()
    console.print("[bold cyan]EKPP — Living Documentation Sync[/bold cyan]\n")

    from venruk.product.knowledge import get_knowledge_service
    from venruk.workspace import create_workspace

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    result = get_knowledge_service(project_root=root).sync_documentation(ws, force=force)

    console.print(f"Status:     [bold]{result.status}[/bold]")
    console.print(f"  Refreshed: {result.refreshed_n}")
    console.print(f"  Stale left: {result.stale_remaining}")
    if result.message:
        console.print(f"  Message:   {result.message}")


@app.command(name="onboard")
def onboard(
    path: Path = typer.Argument(Path("."), help="Project directory"),
) -> None:
    """Run onboarding pack — passport, blueprint, report, and publish."""
    _require_knowledge()
    print_banner()
    console.print("[bold cyan]EKPP — Onboarding Pack[/bold cyan]\n")

    from venruk.product.knowledge import ONBOARDING_STEPS, get_knowledge_service
    from venruk.workspace import create_workspace

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    result = get_knowledge_service(project_root=root).onboard(ws)

    console.print(f"[green]{result.message}[/green]")
    console.print(f"  Steps:     {', '.join(result.steps_completed)}")
    console.print(f"  Expected:  {', '.join(ONBOARDING_STEPS)}")
    console.print(f"  Manifests: {len(result.manifest_ids)}")
    for key, value in result.artifact_ids.items():
        console.print(f"  {key}: {value}")


@app.command(name="due-diligence")
def due_diligence(
    path: Path = typer.Argument(Path("."), help="Project directory"),
) -> None:
    """Run investor due-diligence pack (requires product.knowledge.due_diligence)."""
    _require_knowledge()
    print_banner()
    console.print("[bold cyan]EKPP — Due Diligence Pack[/bold cyan]\n")

    from venruk.product.knowledge import get_knowledge_service
    from venruk.workspace import create_workspace

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    try:
        result = get_knowledge_service(project_root=root).due_diligence(ws)
    except ValueError as exc:
        print_error(str(exc))
        raise typer.Exit(code=1) from exc

    console.print(f"[green]{result.message}[/green]")
    console.print(f"  Report:    {result.artifact_ids.get('report', 'n/a')}")
    console.print(f"  Compliance: {result.compliance_path or 'n/a'}")
    console.print(f"  Manifests: {len(result.manifest_ids)}")
