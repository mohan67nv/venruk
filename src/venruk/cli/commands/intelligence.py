"""Intelligence run command — unified scan → analyze → memory loop (ADR-002)."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.core.constants import normalize_scanner_modules
from venruk.core.models import ScanMode
from venruk.utils.logger import setup_logging

app = typer.Typer(help="Engineering intelligence (Gen1–3 orchestration)")
console = Console()


@app.command("run")
def intelligence_run(
    path: Path = typer.Argument(Path("."), help="Project directory."),
    no_scan: bool = typer.Option(
        False,
        "--no-scan",
        help="Analyze latest persisted scan without re-scanning.",
    ),
    scan_id: str | None = typer.Option(None, "--scan-id", help="Specific scan to analyze."),
    profile: str | None = typer.Option(
        None,
        "--profile",
        "-p",
        help="Scan profile when scanning (developer, security, …).",
    ),
    all_scanners: bool = typer.Option(False, "--all", help="Run all scanners when scanning."),
    no_store: bool = typer.Option(False, "--no-store", help="Skip persisting scan to store."),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """
    Run the full intelligence loop: scan → store → analyze → memory.

    Re-run with ``--no-scan`` to analyze the latest persisted scan without
    re-scanning (compound memory grows across runs).
    """
    setup_logging(verbose=verbose)
    modules = None
    if all_scanners:
        base = [
            "secrets", "quality", "sast", "dependencies", "architecture",
            "config_audit", "docker", "kubernetes", "terraform", "external",
        ]
        modules = normalize_scanner_modules(base)

    orchestrator = IntelligenceRuntimeOrchestrator(path.resolve())
    result = orchestrator.run(
        scan=not no_scan,
        scan_id=scan_id,
        modules=modules,
        profile_name=profile,
        scan_mode=ScanMode.FULL if all_scanners else ScanMode.QUICK,
        persist=not no_store,
    )

    if result.errors:
        for err in result.errors:
            console.print(f"[red]Error:[/red] {err}")
        raise typer.Exit(1)

    table = Table(title="Intelligence Run Diagnostics")
    table.add_column("Step")
    table.add_column("Status")
    table.add_column("Message")
    table.add_column("ms", justify="right")
    for d in result.diagnostics:
        style = "green" if d.status == "ok" else ("yellow" if d.status == "skipped" else "red")
        table.add_row(d.step, f"[{style}]{d.status}[/{style}]", d.message, f"{d.duration_ms:.0f}")
    console.print(table)

    if result.platform_result is not None:
        pr = result.platform_result
        console.print(
            f"\n[bold cyan]Intelligence complete[/bold cyan] "
            f"scan={result.scan_id} profile={result.profile.value}\n"
            f"  Findings: {pr.finding_count}  "
            f"Entities: {pr.entity_count}  "
            f"Capabilities: {pr.capability_count}  "
            f"Health: {pr.repository_health}"
        )
    for w in result.warnings:
        console.print(f"[yellow]Warning:[/yellow] {w}")
