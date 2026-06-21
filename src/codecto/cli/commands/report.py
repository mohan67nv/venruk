import os
from pathlib import Path

import typer
from rich.console import Console

from codecto.core.cache import CacheManager
from codecto.reports.generator import ReportGenerator, ReportFormat
from codecto.scoring.engine import calculate_scores

app = typer.Typer(help="Report generation commands")
console = Console(stderr=True)


@app.command("generate")
def generate_report(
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

    try:
        fmt_enum = ReportFormat(format.lower())
    except ValueError:
        console.print(f"[bold red]Invalid format '{format}'.[/bold red] Choose from json, sarif, markdown, html.")
        raise typer.Exit(code=1)

    # Generate Report
    generator = ReportGenerator(output_dir=root_path)
    output_path = generator.generate(
        findings=all_findings,
        score_card=score_card,
        format=fmt_enum,
        output_prefix=output
    )

    console.print(f"\n[bold green]Report generated successfully at:[/bold green] {output_path}")

# Expose a default callback so `codecto report` runs generate
@app.callback(invoke_without_command=True)
def main(ctx: typer.Context, format: str = "html", output: str = "codecto_report"):
    if ctx.invoked_subcommand is None:
        generate_report(format=format, output=output)
