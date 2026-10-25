"""EEP CLI — ``venruk execute`` (program section 13)."""
from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console

from venruk.cli.output.console import print_banner, print_error
from venruk.product.feature_flags import is_product_enabled

app = typer.Typer(help="Engineering Execution Program")
console = Console(stderr=True)


def _require_execution() -> None:
    if not is_product_enabled("product.execution"):
        print_error("Product capability 'product.execution' is disabled")
        raise typer.Exit(code=1)


@app.command(name="execute")
def execute(
    path: Path = typer.Argument(Path("."), help="Project directory"),
    auto: bool = typer.Option(False, "--auto", help="Use ModelRouter for patch generation"),
) -> None:
    """Run the assisted execution pipeline (diagnose → plan → patch)."""
    _require_execution()
    print_banner()
    console.print("[bold cyan]Engineering Execution Program — assisted run[/bold cyan]\n")

    from venruk.product.execution import get_execution_service
    from venruk.workspace import create_workspace

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    service = get_execution_service(project_root=root)
    session = service.open_session(
        repository=root.name,
        trigger="cli",
        workspace=ws,
    )
    plan = service.plan_session(session.session_id, ws)
    patches = service.generate_patches(
        session.session_id,
        ws,
        use_model_router=auto,
    )
    console.print(f"[green]Session {session.session_id}[/green]")
    console.print(f"  Root causes: {len(plan.get('root_causes', []))}")
    console.print(f"  Fix plans:   {len(plan.get('fix_plans', []))}")
    total = sum(len(v) for v in patches.get("patch_candidates", {}).values())
    console.print(f"  Candidates:  {total}")
    console.print(f"  Status:      {patches['session']['status']}")


def ci_recover(
    session_id: str,
    path: Path = Path("."),
) -> None:
    """CI recovery implementation — invoked by ``venruk ci recover``."""
    _require_execution()
    if not is_product_enabled("product.execution.ci_recovery"):
        print_error("product.execution.ci_recovery is disabled")
        raise typer.Exit(code=1)

    from venruk.product.execution import get_execution_service
    from venruk.workspace import create_workspace

    root = path.resolve()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    service = get_execution_service(project_root=root)
    result = service.recover_ci(session_id, ws)
    recovery = result["recovery"]
    console.print(f"Recovery status: [bold]{recovery['status']}[/bold]")
    if recovery.get("message"):
        console.print(f"  {recovery['message']}")
    if recovery.get("attempt_n"):
        console.print(f"  Attempt: {recovery['attempt_n']}")
