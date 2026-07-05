"""Product-layer CLI commands (Sprint 9) — identity, story, roast, wrapped, celebrate.

Thin CLI surface over the product facades. Every command respects the product
feature flags and the DDE guardrail pipeline (delight commands never bypass it).
"""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from venruk.product.feature_flags import is_product_enabled

app = typer.Typer(help="Venruk product experiences (identity, voice, delight).")
console = Console()


def _build_workspace(path: Path):
    from venruk.workspace import create_workspace

    return create_workspace(path.resolve(), persist=False, notify_runtime=False)


def _guard(flag: str) -> None:
    if not is_product_enabled(flag):
        console.print(f"[yellow]Product capability '{flag}' is disabled.[/yellow]")
        raise typer.Exit(code=1)


@app.command()
def identity(path: Path = typer.Argument(Path("."))) -> None:
    """Show the repository's engineering identity (PC-01)."""
    _guard("product.identity")
    from venruk.product.identity import get_identity_service

    ws = _build_workspace(path)
    ident = get_identity_service(project_root=path).derive(ws)
    console.print(f"[bold]{ws.repo_id}[/bold] — {ident.identity_level} (grade {ident.grade}, score {ident.health_score})")
    if ident.achievements:
        console.print("Achievements:")
        for ach in ident.achievements:
            console.print(f"  • {ach.get('label')} ({ach.get('evidence')})")


@app.command()
def story(path: Path = typer.Argument(Path(".")), tone: str = "professional") -> None:
    """Generate an engineering story/narrative (PC-02)."""
    _guard("product.voice")
    from venruk.product.voice import get_narrative_engine

    ws = _build_workspace(path)
    narrative = get_narrative_engine(project_root=path).narrative(ws, kind="story", tone=tone)
    console.print(narrative.text)


@app.command()
def roast(path: Path = typer.Argument(Path("."))) -> None:
    """Roast the repository (code/architecture only — never people) (DDE)."""
    _guard("product.delight")
    _run_delight(path, "roast")


@app.command()
def compliment(path: Path = typer.Argument(Path("."))) -> None:
    """Compliment the repository (DDE)."""
    _guard("product.delight")
    _run_delight(path, "compliment")


@app.command()
def wrapped(path: Path = typer.Argument(Path("."))) -> None:
    """Engineering Wrapped summary (DDE)."""
    _guard("product.delight")
    _run_delight(path, "wrapped")


@app.command()
def celebrate(path: Path = typer.Argument(Path("."))) -> None:
    """Celebrate engineering progress (DDE)."""
    _guard("product.delight")
    _run_delight(path, "celebrate")


def _run_delight(path: Path, kind: str) -> None:
    from venruk.product.delight import get_delight_runtime
    from venruk.product.delight.guardrails import GuardrailRejection

    ws = _build_workspace(path)
    try:
        experience = get_delight_runtime(project_root=path).generate(ws, kind)
    except GuardrailRejection as exc:
        console.print(f"[yellow]Blocked at {exc.stage.value}: {exc.reason}[/yellow]")
        raise typer.Exit(code=1)
    console.print(experience.get("text", experience))
