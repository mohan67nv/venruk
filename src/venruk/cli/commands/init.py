"""
venruk init — initialize a .venruk.yml configuration file.
"""

from __future__ import annotations

from pathlib import Path

import typer

from venruk.cli.output.console import print_error, print_success, print_warning
from venruk.core.config import generate_default_config
from venruk.core.constants import CONFIG_FILE_NAME

init_app = typer.Typer(name="init", help="Initialize Venruk configuration.")


@init_app.callback(invoke_without_command=True)
def init(
    path: Path = typer.Argument(
        default=Path("."),
        help="Project directory to initialize.",
    ),
    force: bool = typer.Option(
        False, "--force", "-f",
        help="Overwrite existing config file.",
    ),
) -> None:
    """
    Create a .venruk.yml configuration file with sensible defaults.

    Examples:

        venruk init              # Initialize in current directory
        venruk init ./my-project # Initialize in specific directory
        venruk init --force      # Overwrite existing config
    """
    config_path = path / CONFIG_FILE_NAME

    if config_path.exists() and not force:
        print_warning(
            f"{CONFIG_FILE_NAME} already exists. Use --force to overwrite."
        )
        raise typer.Exit(code=0)

    try:
        config_content = generate_default_config()
        config_path.write_text(config_content)
        print_success(f"Created {config_path}")

    except Exception as e:
        print_error(f"Failed to create config: {e}")
        raise typer.Exit(code=1)
