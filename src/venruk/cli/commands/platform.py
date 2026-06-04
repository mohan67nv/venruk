"""Foundation platform commands — FND1 integrity and observability."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from venruk.platform.snapshot_integrity import run_snapshot_integrity_check

console = Console(stderr=True)
app = typer.Typer(help="Platform hardening — SLOs, integrity, observability.")


@app.command("verify-snapshots")
def verify_snapshots(
    path: str = typer.Argument(".", help="Project root to verify."),
    limit: int = typer.Option(20, help="Maximum recent snapshots to check."),
) -> None:
    """Re-verify content_hash for recent snapshots (daily integrity job)."""
    report = run_snapshot_integrity_check(Path(path), limit=limit)
    if report.checked == 0:
        console.print("[dim]No snapshots found — nothing to verify.[/dim]")
        raise typer.Exit(code=0)
    if report.ok:
        console.print(f"[green]OK[/green]: {report.passed}/{report.checked} snapshots verified.")
        raise typer.Exit(code=0)
    console.print(
        f"[red]FAIL[/red]: {len(report.failed_snapshot_ids)} snapshot(s) failed hash verification."
    )
    for snapshot_id in report.failed_snapshot_ids:
        console.print(f"  - {snapshot_id}")
    raise typer.Exit(code=1)
