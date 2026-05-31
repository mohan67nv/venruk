"""Enterprise Dashboard CLI — local Face web console."""
from __future__ import annotations

import os
import socket

import typer
import uvicorn
from rich.console import Console

app = typer.Typer(
    help="Enterprise Dashboard commands (default: start local Face console; use --port / -p)",
    rich_markup_mode="rich",
)
console = Console()


def _port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((host, port))
        except OSError:
            return True
    return False


def _run_dashboard(host: str, port: int, *, reload: bool = False) -> None:
    if _port_in_use(host, port):
        console.print(
            f"[bold red]Port {port} is already in use[/bold red] on {host} "
            "(another process or Docker container may be bound there)."
        )
        console.print(
            f"Try: [cyan]venruk dashboard --port {port + 1}[/cyan] "
            f"or stop the process using port {port}."
        )
        console.print(
            "[dim]If the dashboard was started before a code upgrade, stop the old "
            "process and restart — new Face modes require a fresh server.[/dim]"
        )
        raise typer.Exit(code=1)

    reload_enabled = reload or os.environ.get("VENRUK_DASHBOARD_RELOAD", "").lower() in {
        "1",
        "true",
        "yes",
    }
    console.print(
        f"🚀 [bold green]Starting Venruk Dashboard on http://{host}:{port}[/bold green]"
    )
    if reload_enabled:
        console.print("[dim]Auto-reload enabled — Python changes apply without manual restart.[/dim]")
    try:
        uvicorn.run(
            "venruk.dashboard.server:app",
            host=host,
            port=port,
            log_level="info",
            reload=reload_enabled,
        )
    except ImportError:
        console.print(
            "[bold red]Error:[/bold red] FastAPI and uvicorn are required for the dashboard. "
            "Run `uv pip install fastapi uvicorn`."
        )
        raise typer.Exit(code=1) from None


@app.command("start")
def start_dashboard(
    host: str = typer.Option("127.0.0.1", "--host", help="Host IP to bind to"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to bind to"),
    reload: bool = typer.Option(
        False,
        "--reload",
        help="Reload Python modules when source changes (local development)",
    ),
) -> None:
    """Start the Venruk Enterprise Dashboard locally."""
    _run_dashboard(host, port, reload=reload)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    host: str = typer.Option("127.0.0.1", "--host", help="Host IP to bind to"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to bind to"),
    reload: bool = typer.Option(
        False,
        "--reload",
        help="Reload Python modules when source changes (local development)",
    ),
) -> None:
    """Start the dashboard when no subcommand is given (`venruk dashboard`)."""
    if ctx.invoked_subcommand is None:
        _run_dashboard(host, port, reload=reload)
