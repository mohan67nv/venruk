"""SBOM CLI — export via SBOM foundation module."""
from __future__ import annotations

from enum import Enum
from pathlib import Path

import typer
from rich.console import Console

from venruk.sbom.builder import collect_sbom_components
from venruk.sbom.export import SBOMExporter, build_sbom_from_dependencies
from venruk.sbom.models import SBOMFormat

console = Console()
sbom_app = typer.Typer(help="Software Bill of Materials commands.")


class ExportFormat(str, Enum):
    cyclonedx = "cyclonedx"
    spdx = "spdx"


@sbom_app.command("export")
def export_sbom(
    path: Path = typer.Argument(Path("."), help="Project directory."),
    output: Path = typer.Option(Path("sbom.json"), "--output", "-o", help="Output file."),
    fmt: ExportFormat = typer.Option(
        ExportFormat.cyclonedx,
        "--format",
        "-f",
        help="SBOM format (cyclonedx or spdx).",
    ),
) -> None:
    """Export SBOM from project dependency manifests."""
    console.print(f"[bold blue]Exporting Venruk SBOM for {path}...[/bold blue]")
    components = collect_sbom_components(path.resolve())
    document = build_sbom_from_dependencies(path.resolve(), components)
    sbom_format = SBOMFormat.SPDX if fmt == ExportFormat.spdx else SBOMFormat.CYCLONEDX
    exporter = SBOMExporter()
    out_path = exporter.export_to_file(document, sbom_format, output)
    console.print(
        f"✅ SBOM exported ({document.component_count} components, {sbom_format.value})."
    )
    console.print(f"📄 Saved to [bold green]{out_path}[/bold green]")


def run_sbom(
    path: Path = typer.Argument(Path("."), help="Project directory."),
    output: Path = typer.Option(Path("sbom.json"), "--output", "-o", help="Output file."),
) -> None:
    """Legacy entry — delegates to export (CycloneDX)."""
    export_sbom(path=path, output=output, fmt=ExportFormat.cyclonedx)
