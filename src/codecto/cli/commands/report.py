import os
from pathlib import Path

import typer
from rich.console import Console

from codecto.core.cache import CacheManager
from codecto.reports.generator import generate_report
from codecto.scoring.engine import calculate_scores
from codecto.core.models import ScanResult
from datetime import UTC, datetime

app = typer.Typer(help="Report generation commands")
console = Console(stderr=True)


@app.command("generate")
def generate_report_cmd(
    format: str = typer.Option("html", "--format", "-f", help="Output format (json, sarif, markdown, html)"),
    output: str = typer.Option("codecto_report", "--output", "-o", help="Output file prefix/path (extension added automatically if missing)"),
):
    """
    Generate a standalone report from the latest cached scan results.
    """
    root_path = Path(os.getcwd())
    cache_manager = CacheManager(root_path)

    # Extract all findings from cache
    all_findings = []
    files_data = cache_manager._cache_data.get("files", {})
    
    if not files_data:
        console.print("[bold red]No scan cache found.[/bold red] Please run `codecto scan` first before generating a report.")
        raise typer.Exit(code=1)

    for file_path, data in files_data.items():
        if "findings" in data:
            for f_dict in data["findings"]:
                try:
                    # Deserialize finding
                    all_findings.append(cache_manager._dict_to_finding(f_dict))
                except Exception as e:
                    console.print(f"[yellow]Failed to restore a cached finding: {e}[/yellow]")

    console.print(f"Loaded {len(all_findings)} findings from cache.")

    # Calculate scores
    score_card = calculate_scores(all_findings)

    valid_formats = ["json", "sarif", "markdown", "md", "html"]
    fmt_str = format.lower()
    if fmt_str not in valid_formats:
        console.print(f"[bold red]Invalid format '{format}'.[/bold red] Choose from json, sarif, markdown, html.")
        raise typer.Exit(code=1)

    # Construct a dummy ScanResult
    result = ScanResult(
        project_name=root_path.name,
        scan_id="report-gen",
        timestamp=datetime.now(UTC),
        duration_seconds=0.0,
        findings=all_findings,
        scores=score_card,
        scanners_run=[],
        files_scanned=len(files_data),
        lines_scanned=0,
        languages_detected=[],
        frameworks_detected=[],
    )

    # Generate Report
    ext = fmt_str if fmt_str != "markdown" else "md"
    out_path = Path(output) if "." in output else Path(f"{output}.{ext}")
    generate_report(
        result=result,
        format=fmt_str,
        output_path=out_path
    )

    console.print(f"\n[bold green]Report generated successfully at:[/bold green] {out_path}")

# Expose a default callback so `codecto report` runs generate
@app.callback(invoke_without_command=True)
def main(ctx: typer.Context, format: str = "html", output: str = "codecto_report"):
    if ctx.invoked_subcommand is None:
        generate_report_cmd(format=format, output=output)
