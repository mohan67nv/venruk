"""
venruk config — view and manage configuration.
"""

from __future__ import annotations

import typer
import yaml
from pathlib import Path

from venruk.cli.output.console import console, print_error, print_success
from venruk.core.config import load_config, generate_default_config
from venruk.core.constants import CONFIG_FILE_NAME

config_app = typer.Typer(
    name="config",
    help="View and manage Venruk configuration.",
    no_args_is_help=True,
)


def _render_config(path: Path) -> None:
    """Load and display resolved configuration for a project directory."""
    try:
        config = load_config(path)
        # Convert to dict and dump as YAML for readability
        config_dict = config.model_dump(exclude_none=True)
        yaml_str = yaml.dump(config_dict, sort_keys=False)
        
        from rich.syntax import Syntax
        from rich.panel import Panel
        
        syntax = Syntax(yaml_str, "yaml", theme="monokai", line_numbers=False)
        panel = Panel(syntax, title="Resolved Configuration", border_style="cyan")
        console.print(panel)
        
    except Exception as e:
        print_error(f"Failed to load configuration: {e}")
        raise typer.Exit(code=1)


@config_app.command()
def view(
    path: Path = typer.Argument(
        default=Path("."),
        help="Project directory to load configuration from.",
    ),
) -> None:
    """
    View the currently resolved configuration.

    This merges the default settings with any local .venruk.yml file.
    """
    _render_config(path)


@config_app.command(name="show")
def show(
    path: Path = typer.Argument(
        default=Path("."),
        help="Project directory to load configuration from.",
    ),
) -> None:
    """Alias for `venruk config view` (PQP-3 golden path)."""
    _render_config(path)


@config_app.command()
def generate(
    path: Path = typer.Argument(
        default=Path("."),
        help="Project directory to generate configuration in.",
    ),
    force: bool = typer.Option(
        False, "--force", "-f",
        help="Overwrite existing config file.",
    ),
) -> None:
    """
    Generate a default .venruk.yml file (alias for `venruk init`).
    """
    config_path = path / CONFIG_FILE_NAME

    if config_path.exists() and not force:
        print_error(f"{CONFIG_FILE_NAME} already exists. Use --force to overwrite.")
        raise typer.Exit(code=1)

    try:
        config_content = generate_default_config()
        config_path.write_text(config_content)
        print_success(f"Generated default configuration at {config_path}")

    except Exception as e:
        print_error(f"Failed to generate config: {e}")
        raise typer.Exit(code=1)
