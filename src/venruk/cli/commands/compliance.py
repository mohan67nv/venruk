"""Compliance evidence export CLI (Phase 3E.3)."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(help="Compliance evidence packages for auditors")
console = Console()


@app.command("export")
def export_compliance(
    path: Path = typer.Argument(Path("."), help="Project root."),
    output: Path | None = typer.Option(None, "-o", help="Output JSON path."),
) -> None:
    """Generate SOC2/ISO evidence package from latest stored scan."""
    from venruk.compliance.reporter import ComplianceReporter
    from venruk.intelligence.context import IntelligenceContextProvider
    from venruk.store import StoreFactory

    root = path.resolve()
    store = StoreFactory.resolve(root)
    load = IntelligenceContextProvider(store).load_latest()
    if not load.ok or load.context is None:
        console.print(f"[red]Error:[/red] {load.message}")
        raise typer.Exit(1)

    findings = list(load.context.scan_result.findings)
    audit_path = root / ".venruk" / "store" / "audit.jsonl"
    reporter = ComplianceReporter()
    package = reporter.generate(
        findings,
        scan_id=load.context.scan_id,
        audit_log_path=audit_path if audit_path.exists() else None,
    )
    out = output or root / ".venruk" / f"compliance-{load.context.scan_id}.json"
    reporter.export_json(package, out)
    console.print(f"[green]Exported[/green] compliance evidence → {out}")
