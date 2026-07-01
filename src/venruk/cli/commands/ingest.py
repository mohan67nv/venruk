import json
import shutil
from pathlib import Path

import typer
from rich.console import Console

console = Console()


def run_ingest(
    file_path: Path = typer.Argument(..., help="Path to the external scan report file (e.g. trivy.json)"),
    format: str = typer.Option("auto", "--format", "-f", help="Format of the report (trivy, semgrep, sarif, auto)"),
    project_root: Path = typer.Option(Path("."), "--project-root", help="Repository root for report storage"),
):
    """
    Ingest external security reports (Trivy, Semgrep, SARIF) into Venruk.
    """
    if not file_path.exists():
        console.print(f"[bold red]Error:[/bold red] File {file_path} not found.")
        raise typer.Exit(1)

    root = project_root.resolve()
    reports_dir = root / ".venruk-reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    detected = format
    if detected == "auto":
        if file_path.suffix.lower() in {".sarif", ".json"}:
            try:
                data = json.loads(file_path.read_text(encoding="utf-8"))
                if "runs" in data:
                    detected = "sarif"
                elif "results" in data and "errors" in data:
                    detected = "semgrep"
                elif "Results" in data:
                    detected = "trivy"
            except json.JSONDecodeError:
                detected = "unknown"
        else:
            detected = "unknown"

    if detected == "sarif":
        from venruk.scanners.external.sarif_normalizer import (
            deduplicate_findings,
            detect_sarif_tool,
            normalize_sarif_document,
        )

        data = json.loads(file_path.read_text(encoding="utf-8"))
        tool = detect_sarif_tool(data)
        findings = deduplicate_findings(normalize_sarif_document(data))
        target_file = reports_dir / f"ingested_sarif_{tool.replace(' ', '_')}_{file_path.name}"
        target_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        console.print(
            f"✅ [bold green]Normalized SARIF[/bold green] from {tool}: "
            f"{len(findings)} finding(s) ready for next scan"
        )
    else:
        target_file = reports_dir / f"ingested_{detected}_{file_path.name}"
        shutil.copy2(file_path, target_file)
        console.print(f"✅ [bold green]Successfully ingested[/bold green] {file_path.name}")

    console.print(f"Stored at [cyan]{target_file}[/cyan]")
    console.print("Venruk will parse this during the next [bold cyan]venruk scan[/bold cyan].")
