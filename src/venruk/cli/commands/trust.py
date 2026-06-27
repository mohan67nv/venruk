"""Trust Foundation CLI — export, audit, purge (Phase 2A–3E)."""
from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(help="Trust Foundation — audit export and signed bundles")
console = Console()


@app.command("export-bundle")
def export_bundle(
    path: Path = typer.Argument(Path("."), help="Project root."),
    scan_id: str | None = typer.Option(None, "--scan-id", help="Scan to export."),
    output: Path | None = typer.Option(None, "-o", help="Output JSON file."),
) -> None:
    """Export signed intelligence bundle for auditors (TF-2/2A.3)."""
    from venruk.intelligence.context import IntelligenceContextProvider
    from venruk.intelligence.platform.platform import EngineeringIntelligencePlatform
    from venruk.store import StoreFactory
    from venruk.trust.signing import sign_bundle

    root = path.resolve()
    store = StoreFactory.resolve(root)
    provider = IntelligenceContextProvider(store)
    load = provider.load_by_id(scan_id) if scan_id else provider.load_latest()
    if not load.ok or load.context is None:
        console.print(f"[red]Error:[/red] {load.message}")
        raise typer.Exit(1)

    ctx = load.context
    platform = EngineeringIntelligencePlatform(context=ctx)
    result = platform.analyze()

    payload = {
        "scan_id": ctx.scan_id,
        "scan_result": ctx.scan_result.to_dict(),
        "platform_summary": {
            "finding_count": result.finding_count,
            "entity_count": result.entity_count,
            "capability_count": result.capability_count,
            "repository_health": result.repository_health,
        },
        "provenance": (ctx.scan_result.metadata or {}).get("provenance", {}),
    }
    bundle = sign_bundle(ctx.scan_id, payload)
    out_path = output or root / ".venruk" / f"bundle-{ctx.scan_id}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "bundle_version": bundle.bundle_version,
                "scan_id": bundle.scan_id,
                "payload_hash": bundle.payload_hash,
                "signature": bundle.signature,
                "created_at": bundle.created_at.isoformat(),
                "payload": bundle.payload,
            },
            indent=2,
            default=str,
        )
    )
    console.print(f"[green]Exported[/green] signed bundle → {out_path}")


@app.command("purge-scan")
def purge_scan_cmd(
    scan_id: str = typer.Argument(..., help="Scan ID to erase (GDPR)."),
    path: Path = typer.Argument(Path("."), help="Project root."),
    actor: str = typer.Option("admin", "--actor"),
) -> None:
    """GDPR erasure — delete scan from store with audit trail (TF-4)."""
    from venruk.store import StoreFactory
    from venruk.trust.purge import purge_scan

    root = path.resolve()
    store = StoreFactory.resolve(root)
    if purge_scan(store, scan_id, actor=actor, project_root=root):
        console.print(f"[green]Purged[/green] scan {scan_id}")
    else:
        console.print(f"[yellow]Scan not found:[/yellow] {scan_id}")
        raise typer.Exit(1)


@app.command("audit-log")
def show_audit_log(
    path: Path = typer.Argument(Path("."), help="Project root."),
    tail: int = typer.Option(20, "--tail", "-n", help="Lines to show."),
) -> None:
    """Show recent audit events from store audit.jsonl."""
    log_path = path.resolve() / ".venruk" / "store" / "audit.jsonl"
    if not log_path.exists():
        console.print("[yellow]No audit log yet. Run a scan with store persist.[/yellow]")
        raise typer.Exit(0)
    lines = log_path.read_text().strip().splitlines()
    for line in lines[-tail:]:
        console.print(line)
