import os
from pathlib import Path

import typer
from rich.console import Console

from venruk.reports.generator import generate_face_report, infer_format_from_path

app = typer.Typer(help="Report generation commands")
console = Console(stderr=True)


@app.command("generate")
def generate_report_cmd(
    format: str = typer.Option("html", "--format", "-f", help="Output format (json, markdown, html, terminal)"),
    output: str = typer.Option("venruk_report", "--output", "-o", help="Output file prefix/path (extension added automatically if missing)"),
    profile: str = typer.Option("developer", "--profile", "-p", help="ScanReport profile"),
):
    """
    Generate a ScanReport v1 export from the Face pipeline.
    """
    root_path = Path(os.getcwd())

    valid_formats = ["json", "markdown", "md", "html", "terminal", "pdf"]
    fmt_str = format.lower()
    if fmt_str not in valid_formats:
        console.print(f"[bold red]Invalid format '{format}'.[/bold red] Choose from json, markdown, html, terminal.")
        raise typer.Exit(code=1)

    ext = fmt_str if fmt_str != "markdown" else "md"
    out_path = Path(output) if "." in output else Path(f"{output}.{ext}")

    try:
        generate_face_report(
            root_path,
            format=fmt_str if fmt_str != "md" else "markdown",
            output_path=out_path,
            profile=profile,
            persist=True,
        )
    except Exception as exc:
        console.print(f"[bold red]Report generation failed:[/bold red] {exc}")
        raise typer.Exit(code=1) from exc

    console.print(f"\n[bold green]ScanReport generated successfully at:[/bold green] {out_path}")

# Expose a default callback so `venruk report` runs generate
@app.callback(invoke_without_command=True)
def main(ctx: typer.Context, format: str = "html", output: str = "venruk_report"):
    if ctx.invoked_subcommand is None:
        generate_report_cmd(format=format, output=output)
