"""
``codecto db`` — database management commands.

Provides a thin, user-friendly wrapper around Alembic so developers never
need to remember Alembic flags or the exact invocation pattern.

Commands
--------
  codecto db upgrade          Apply all pending migrations (default: head)
  codecto db downgrade        Roll back one migration (default: -1)
  codecto db status           Show current revision and pending migrations
  codecto db history          List full migration history
  codecto db revision         Generate a new migration file from model changes
  codecto db url              Print the active DATABASE_URL (redacted)

All commands respect the SUPABASE_DB_URL / DATABASE_URL environment variables.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(
    name="db",
    help="Database migration management (Alembic).",
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True)

# Resolve the project root (where alembic.ini lives) relative to this file.
# Walks up from src/codecto/cli/commands/ → project root.
_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_ALEMBIC_INI = _PROJECT_ROOT / "alembic.ini"


def _run_alembic(*args: str) -> int:
    """
    Invoke Alembic as a subprocess using the project's virtual-env Python.

    Using subprocess (rather than calling Alembic's Python API directly)
    ensures the correct working directory, ``alembic.ini``, and environment
    variables are always respected, mirroring what a developer would type in
    the terminal.
    """
    if not _ALEMBIC_INI.exists():
        err_console.print(
            f"[red]alembic.ini not found at {_ALEMBIC_INI}[/red]\n"
            "Make sure you are running from the project root."
        )
        raise typer.Exit(code=1)

    cmd = [sys.executable, "-m", "alembic", "-c", str(_ALEMBIC_INI), *args]
    result = subprocess.run(cmd, cwd=str(_PROJECT_ROOT))
    return result.returncode


def _show_db_url() -> None:
    """Print the active DB URL with sensitive parts redacted."""
    from codecto.dashboard.models.db import get_database_url
    url = get_database_url()
    # Redact password: postgresql://user:PASSWORD@host/db → user:***@host/db
    if "@" in url:
        scheme_user, rest = url.split("@", 1)
        if ":" in scheme_user:
            scheme_user_parts = scheme_user.rsplit(":", 1)
            url = f"{scheme_user_parts[0]}:***@{rest}"
    console.print(f"[dim]Active DATABASE_URL:[/dim] [cyan]{url}[/cyan]")


# ── Commands ──────────────────────────────────────────────────────────────────

@app.command("upgrade")
def upgrade(
    revision: str = typer.Argument(
        "head",
        help="Target revision. Use 'head' for latest, '+1' for next, 'base' to revert all.",
    ),
) -> None:
    """
    Apply pending database migrations.

    Examples:

      codecto db upgrade           # apply all pending → 'head'
      codecto db upgrade +1        # apply one migration
      codecto db upgrade 0002      # apply up to a specific revision
    """
    _show_db_url()
    console.print(f"[bold green]→ Upgrading to:[/bold green] {revision}")
    rc = _run_alembic("upgrade", revision)
    if rc == 0:
        console.print("[bold green]✓ Migrations applied successfully.[/bold green]")
    else:
        err_console.print("[bold red]✗ Migration failed.[/bold red]")
        raise typer.Exit(code=rc)


@app.command("downgrade")
def downgrade(
    revision: str = typer.Argument(
        "-1",
        help="Target revision. '-1' rolls back one step, 'base' reverts everything.",
    ),
) -> None:
    """
    Roll back database migrations.

    Examples:

      codecto db downgrade         # roll back one step (default: -1)
      codecto db downgrade -2      # roll back two steps
      codecto db downgrade base    # revert ALL migrations (destructive!)
    """
    if revision == "base":
        confirm = typer.confirm(
            "⚠  Rolling back to 'base' will DROP all tables. Continue?",
            default=False,
        )
        if not confirm:
            console.print("[dim]Cancelled.[/dim]")
            raise typer.Exit()

    _show_db_url()
    console.print(f"[bold yellow]→ Downgrading to:[/bold yellow] {revision}")
    rc = _run_alembic("downgrade", revision)
    if rc == 0:
        console.print("[bold green]✓ Rollback complete.[/bold green]")
    else:
        err_console.print("[bold red]✗ Rollback failed.[/bold red]")
        raise typer.Exit(code=rc)


@app.command("status")
def status() -> None:
    """
    Show the current database revision and any pending migrations.

    Useful in CI to assert the database is up-to-date:

      codecto db status   # exit 0 if up-to-date, non-zero otherwise
    """
    _show_db_url()
    console.print("[bold]Current revision:[/bold]")
    _run_alembic("current")
    console.print("\n[bold]Pending migrations:[/bold]")
    _run_alembic("heads")


@app.command("history")
def history(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Show full details."),
) -> None:
    """Show full migration history."""
    args = ["history", "--verbose"] if verbose else ["history"]
    _run_alembic(*args)


@app.command("revision")
def revision(
    message: str = typer.Argument(..., help="Short description of the schema change."),
    autogenerate: bool = typer.Option(
        True,
        "--autogenerate/--empty",
        help="Auto-detect model changes (default: True). Use --empty for a blank file.",
    ),
) -> None:
    """
    Generate a new migration file.

    Compares your SQLAlchemy models against the live database schema and
    creates a migration file in migrations/versions/.

    Examples:

      codecto db revision "add grade column to scans"
      codecto db revision "rename column" --empty
    """
    _show_db_url()
    args = ["revision", "-m", message]
    if autogenerate:
        args.append("--autogenerate")
        console.print(
            "[bold]→ Comparing models against live DB to generate migration…[/bold]"
        )
    else:
        console.print("[bold]→ Creating empty migration file…[/bold]")

    rc = _run_alembic(*args)
    if rc == 0:
        console.print(
            "[bold green]✓ Migration file created in migrations/versions/[/bold green]\n"
            "[dim]Review the generated file before running 'codecto db upgrade'.[/dim]"
        )
    else:
        err_console.print("[bold red]✗ Failed to generate migration.[/bold red]")
        raise typer.Exit(code=rc)


@app.command("url")
def show_url() -> None:
    """Print the active database URL (password redacted)."""
    _show_db_url()


@app.command("check")
def check() -> None:
    """
    Assert the database is at HEAD (for CI pipelines).

    Exits with code 0 if no migrations are pending, non-zero otherwise.
    Add this to your CI pipeline to prevent deploying with an outdated schema:

      - run: codecto db check
    """
    _show_db_url()
    console.print("[bold]Checking for pending migrations…[/bold]")
    rc = _run_alembic("check")
    if rc == 0:
        console.print("[bold green]✓ Database is up-to-date.[/bold green]")
    else:
        err_console.print(
            "[bold red]✗ Pending migrations detected.[/bold red]\n"
            "Run [cyan]codecto db upgrade[/cyan] to apply them."
        )
        raise typer.Exit(code=1)
