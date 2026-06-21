import json
import uuid
from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console

from codecto.scanners.dependencies import DependencyScanner

console = Console()

def run_sbom(
    path: Path = typer.Argument(Path("."), help="Project directory to scan for dependencies."),
    output: Path = typer.Option(Path("sbom.json"), "--output", "-o", help="Output file path."),
):
    """
    Generate a Software Bill of Materials (SBOM) in CycloneDX format.
    """
    console.print(f"[bold blue]Generating CodeCTO SBOM for {path}...[/bold blue]")

    scanner = DependencyScanner()
    # We use internal methods of DependencyScanner to fetch deps without scanning OSV
    python_deps, _ = scanner._collect_python_deps(path)
    node_deps, _ = scanner._collect_node_deps(path)
    
    all_deps = python_deps + node_deps
    
    # CycloneDX v1.4 format
    sbom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.4",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "tools": [
                {
                    "vendor": "CodeCTO",
                    "name": "codecto",
                    "version": "1.0.0" # Could read from __version__
                }
            ],
            "component": {
                "type": "application",
                "name": path.absolute().name,
                "version": "latest"
            }
        },
        "components": []
    }
    
    for dep in all_deps:
        purl = f"pkg:{scanner._infer_ecosystem(dep).lower()}/{dep.name}@{dep.version_spec.replace('==', '').strip()}"
        component = {
            "type": "library",
            "name": dep.name,
            "version": dep.version_spec.replace("==", "").replace(">=", "").strip() or "unknown",
            "purl": purl,
            "properties": [
                {
                    "name": "codecto:is_dev",
                    "value": str(dep.is_dev).lower()
                }
            ]
        }
        sbom["components"].append(component)

    with open(output, "w", encoding="utf-8") as f:
        json.dump(sbom, f, indent=2)

    console.print(f"✅ SBOM generated successfully with {len(all_deps)} components.")
    console.print(f"📄 Saved to [bold green]{output}[/bold green]")
