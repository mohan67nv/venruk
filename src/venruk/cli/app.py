"""
Main CLI application entry point.

Assembles all commands into the `venruk` CLI using Typer.
"""

from __future__ import annotations

import typer
from rich.console import Console

from venruk import __app_name__, __version__
from venruk.cli.commands.init import init_app
from venruk.cli.commands.scan import scan_app
from venruk.cli.commands.config import config_app
from venruk.cli.commands.ask import app as ask_app
from venruk.cli.commands.dashboard import app as dashboard_app
from venruk.cli.commands.db import app as db_app
from venruk.cli.commands.report import app as report_app
from venruk.cli.commands.ci import app as ci_app
from venruk.cli.commands.fix import app as fix_app
from venruk.cli.commands.execute import app as execute_app
from venruk.cli.commands.knowledge import app as knowledge_app
from venruk.cli.commands.learn import app as learn_app
from venruk.cli.commands.watch import watch_app
from venruk.cli.commands.graph import run_graph, run_merge_graphs
from venruk.cli.commands.sbom import sbom_app
from venruk.cli.commands.ingest import run_ingest
from venruk.cli.commands.simulate import run_blast_radius
from venruk.cli.commands.copilot import run_copilot
from venruk.cli.commands.attack_path import run_attack_path
from venruk.cli.commands.tech_debt import tech_debt
from venruk.cli.commands.intelligence import app as intelligence_app
from venruk.cli.commands.fleet import app as fleet_app
from venruk.cli.commands.trust import app as trust_app
from venruk.cli.commands.learning import app as learning_app
from venruk.cli.commands.mcp import app as mcp_app
from venruk.cli.commands.autonomous import app as autonomous_app
from venruk.cli.commands.saas import app as saas_app
from venruk.cli.commands.compliance import app as compliance_app
from venruk.cli.commands.platform import app as platform_app
from venruk.cli.commands.worker import app as worker_app
from venruk.cli.commands.owner import main as owner_cmd, ownership as ownership_cmd
from venruk.cli.commands.product import app as product_app
console = Console(stderr=True)

# ─── Main App ────────────────────────────────────────────────────────────────

app = typer.Typer(
    name=__app_name__,
    help=(
        "🛡️  [bold cyan]Venruk[/bold cyan] — CTO-in-a-Box\n\n"
        "Unified code auditing platform for security, quality, "
        "architecture, and compliance."
    ),
    rich_markup_mode="rich",
    add_completion=True,
    no_args_is_help=True,
    pretty_exceptions_enable=True,
    pretty_exceptions_show_locals=False,
)

# Register sub-commands
app.registered_commands += scan_app.registered_commands  # `venruk scan`
app.add_typer(config_app, name="config")
app.registered_commands += ask_app.registered_commands # `venruk ask`
app.add_typer(dashboard_app, name="dashboard") # `venruk dashboard`
app.add_typer(db_app, name="db")               # `venruk db upgrade/status/…`
app.add_typer(report_app, name="report") # `venruk report`
app.add_typer(watch_app, name="watch") # `venruk watch`
app.registered_commands += ci_app.registered_commands # `venruk review-pr` and `venruk release-check`
app.registered_commands += fix_app.registered_commands # `venruk fix`
app.registered_commands += execute_app.registered_commands # `venruk execute`
app.registered_commands += knowledge_app.registered_commands # `venruk blueprint`
app.registered_commands += learn_app.registered_commands # `venruk learn`
app.command(name="graph", help="Generate a project graph.")(run_graph)
app.command(name="merge-graphs", help="Merge multiple JSON graphs into an Organization Graph.")(run_merge_graphs)
app.add_typer(sbom_app, name="sbom")
app.command(name="ingest", help="Ingest external security reports.")(run_ingest)
app.command(name="blast-radius", help="Run an Attack Simulation to determine Blast Radius.")(run_blast_radius)
app.command(name="attack-path", help="Calculate the attack path to a vulnerability.")(run_attack_path)
app.command(name="tech-debt", help="Predict architectural decay and technical debt.")(tech_debt)
app.command(name="copilot", help="Launch the interactive Venruk Engineering Copilot.")(run_copilot)
app.add_typer(intelligence_app, name="intelligence")
app.add_typer(fleet_app, name="fleet")
app.add_typer(trust_app, name="trust")
app.add_typer(learning_app, name="learning")
app.add_typer(mcp_app, name="mcp")
app.add_typer(autonomous_app, name="autonomous")
app.add_typer(saas_app, name="saas")
app.add_typer(compliance_app, name="compliance")
app.add_typer(platform_app, name="platform")
app.add_typer(worker_app, name="worker")
app.command(name="owner", help="Inspect ownership for a specific finding.")(owner_cmd)
app.command(name="ownership", help="Alias for 'owner'.")(ownership_cmd)
app.add_typer(product_app, name="product")  # `venruk product identity/story/roast/wrapped/celebrate`

# Make `scan` available as the default by also registering scan_app's callback
app.command(name="scan", help="Scan your project for issues.")(scan_app.registered_callback.callback)
app.command(name="init", help="Initialize Venruk configuration.")(init_app.registered_callback.callback)



@app.command()
def version() -> None:
    """Show the Venruk version."""
    console.print(f"venruk {__version__}")


@app.command()
def info(
    path: str = typer.Argument(
        default=".",
        help="Project directory (optional; defaults to current directory).",
    ),
) -> None:
    """Show project info and loaded plugins."""
    from pathlib import Path

    from venruk.cli.output.console import print_banner
    from venruk.core.constants import CONFIG_FILE_NAME
    from venruk.plugins.loader import load_builtin_plugins, load_plugins
    from venruk.plugins.registry import get_registry

    project_root = Path(path).resolve()
    if not project_root.is_dir():
        console.print(f"[red]Not a directory:[/red] {project_root}")
        raise typer.Exit(code=1)

    print_banner()
    console.print(f"[bold]Project:[/bold] {project_root}")
    config_path = project_root / CONFIG_FILE_NAME
    if config_path.exists():
        console.print(f"[bold]Config:[/bold] {config_path}")
    else:
        console.print(f"[dim]Config:[/dim] no {CONFIG_FILE_NAME} (using defaults)")

    registry = get_registry()
    try:
        load_plugins(registry)
    except Exception:
        load_builtin_plugins(registry)

    console.print("[bold]Loaded Plugins:[/bold]")
    for name, plugin in sorted(registry.all_plugins.items()):
        console.print(
            f"  [cyan]{name}[/cyan] v{plugin.version} — {plugin.description}"
        )

    if registry.count == 0:
        console.print("  [dim]No plugins loaded. Install with: uv pip install -e .[/dim]")

    console.print(f"\n[bold]Total:[/bold] {registry.count} plugins")


def main() -> None:
    """Entry point for the venruk CLI."""
    app()


if __name__ == "__main__":
    main()
