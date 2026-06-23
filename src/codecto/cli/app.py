"""
Main CLI application entry point.

Assembles all commands into the `codecto` CLI using Typer.
"""

from __future__ import annotations

import typer
from rich.console import Console

from codecto import __app_name__, __version__
from codecto.cli.commands.init import init_app
from codecto.cli.commands.scan import scan_app
from codecto.cli.commands.config import config_app
from codecto.cli.commands.ask import app as ask_app
from codecto.cli.commands.dashboard import app as dashboard_app
from codecto.cli.commands.db import app as db_app
from codecto.cli.commands.report import app as report_app
from codecto.cli.commands.ci import app as ci_app
from codecto.cli.commands.fix import app as fix_app
from codecto.cli.commands.watch import watch_app
from codecto.cli.commands.graph import run_graph, run_merge_graphs
from codecto.cli.commands.sbom import run_sbom
from codecto.cli.commands.ingest import run_ingest
from codecto.cli.commands.simulate import run_blast_radius
from codecto.cli.commands.copilot import run_copilot
from codecto.cli.commands.attack_path import run_attack_path
from codecto.cli.commands.tech_debt import tech_debt
from codecto.cli.commands.owner import main as owner_cmd
from codecto.cli.commands.owner import ownership as ownership_cmd
console = Console(stderr=True)

# ─── Main App ────────────────────────────────────────────────────────────────

app = typer.Typer(
    name=__app_name__,
    help=(
        "🛡️  [bold cyan]CodeCTO[/bold cyan] — CTO-in-a-Box\n\n"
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
app.registered_commands += scan_app.registered_commands  # `codecto scan`
app.add_typer(config_app, name="config")
app.registered_commands += ask_app.registered_commands # `codecto ask`
app.add_typer(dashboard_app, name="dashboard") # `codecto dashboard`
app.add_typer(db_app, name="db")               # `codecto db upgrade/status/…`
app.add_typer(report_app, name="report") # `codecto report`
app.add_typer(watch_app, name="watch") # `codecto watch`
app.registered_commands += ci_app.registered_commands # `codecto review-pr` and `codecto release-check`
app.registered_commands += fix_app.registered_commands # `codecto fix`
app.command(name="graph", help="Generate a project graph.")(run_graph)
app.command(name="merge-graphs", help="Merge multiple JSON graphs into an Organization Graph.")(run_merge_graphs)
app.command(name="sbom", help="Generate a CycloneDX SBOM.")(run_sbom)
app.command(name="ingest", help="Ingest external security reports.")(run_ingest)
app.command(name="blast-radius", help="Run an Attack Simulation to determine Blast Radius.")(run_blast_radius)
app.command(name="attack-path", help="Calculate the attack path to a vulnerability.")(run_attack_path)
app.command(name="tech-debt", help="Predict architectural decay and technical debt.")(tech_debt)
app.command(name="copilot", help="Launch the interactive CodeCTO Engineering Copilot.")(run_copilot)
app.command(name="owner", help="Inspect ownership for a specific finding.")(owner_cmd)
app.command(name="ownership", help="Alias for 'owner'.")(ownership_cmd)

# Make `scan` available as the default by also registering scan_app's callback
app.command(name="scan", help="Scan your project for issues.")(scan_app.registered_callback.callback)
app.command(name="init", help="Initialize CodeCTO configuration.")(init_app.registered_callback.callback)



@app.command()
def version() -> None:
    """Show the CodeCTO version."""
    console.print(f"codecto {__version__}")


@app.command()
def info() -> None:
    """Show project info and loaded plugins."""
    from codecto.cli.output.console import print_banner
    from codecto.plugins.loader import load_builtin_plugins, load_plugins
    from codecto.plugins.registry import get_registry

    print_banner()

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
    """Entry point for the codecto CLI."""
    app()


if __name__ == "__main__":
    main()
