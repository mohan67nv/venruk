"""EKPP CLI — ``venruk blueprint`` (program §13)."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from venruk.cli.output.console import print_banner, print_error
from venruk.product.feature_flags import is_product_enabled

app = typer.Typer(help="Engineering Knowledge Publishing")
console = Console(stderr=True)


def _require_knowledge() -> None:
    if not is_product_enabled("product.knowledge"):
        print_error("Product capability 'product.knowledge' is disabled")
        raise typer.Exit(code=1)


@app.command(name="blueprint")
def blueprint(
    kind: str = typer.Argument("architecture", help="Blueprint kind"),
    path: Path = typer.Argument(Path("."), help="Project directory"),
) -> None:
    """Generate an engineering blueprint from knowledge objects."""
    _require_knowledge()
    print_banner()
    console.print(f"[bold cyan]EKPP — {kind} blueprint[/bold cyan]\n")

    from venruk.product.knowledge import get_knowledge_service, template_kinds
    from venruk.workspace import create_workspace

    if kind not in template_kinds():
        print_error(f"Unknown blueprint kind: {kind}. Choose from: {', '.join(template_kinds())}")
        raise typer.Exit(code=1)

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    service = get_knowledge_service(project_root=root)
    try:
        bp = service.generate_blueprint(ws, kind)
    except ValueError as exc:
        print_error(str(exc))
        raise typer.Exit(code=1) from exc

    console.print(f"[green]Blueprint {bp.blueprint_id}[/green]")
    console.print(f"  Kind:      {bp.kind}")
    console.print(f"  Sections:  {len(bp.sections)}")
    console.print(f"  Diagrams:  {len(bp.diagrams)}")
    console.print(f"  Objects:   {len(bp.object_ids)}")
    console.print(f"  Hash:      {bp.content_hash[:16]}…")
