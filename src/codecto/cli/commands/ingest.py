import json
import shutil
from pathlib import Path

import typer
from rich.console import Console

console = Console()

def run_ingest(
    file_path: Path = typer.Argument(..., help="Path to the external scan report file (e.g. trivy.json)"),
    format: str = typer.Option("auto", "--format", "-f", help="Format of the report (trivy, semgrep, sarif, auto)"),
):
    """
    Ingest external security reports (Trivy, Semgrep, SARIF) into CodeCTO.
    """
    if not file_path.exists():
        console.print(f"[bold red]Error:[/bold red] File {file_path} not found.")
        raise typer.Exit(1)

    reports_dir = Path(".codecto-reports")
    reports_dir.mkdir(exist_ok=True)
    
    # Generate a safe filename to avoid overwriting
    target_file = reports_dir / f"ingested_{format}_{file_path.name}"
    
    shutil.copy2(file_path, target_file)
    
    console.print(f"✅ [bold green]Successfully ingested[/bold green] {file_path.name}")
    console.print(f"CodeCTO will automatically parse this during the next [bold cyan]codecto scan[/bold cyan].")
