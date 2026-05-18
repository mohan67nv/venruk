"""Enterprise Dashboard CLI — local Face web console."""
from __future__ import annotations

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


def _run_dashboard(host: str, port: int) -> None:
    if _port_in_use(host, port):
        console.print(
            f"[bold red]Port {port} is already in use[/bold red] on {host} "
            "(another process or Docker container may be bound there)."
        )
        console.print(
            f"Try: [cyan]venruk dashboard --port {port + 1}[/cyan] "
            f"or stop the process using port {port}."
        )
        raise typer.Exit(code=1)

    console.print(
        f"🚀 [bold green]Starting Venruk Dashboard on http://{host}:{port}[/bold green]"
    )
    try:
        uvicorn.run("venruk.dashboard.server:app", host=host, port=port, log_level="info")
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
) -> None:
    """Start the Venruk Enterprise Dashboard locally."""
    _run_dashboard(host, port)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    host: str = typer.Option("127.0.0.1", "--host", help="Host IP to bind to"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to bind to"),
) -> None:
    """Start the dashboard when no subcommand is given (`venruk dashboard`)."""
    if ctx.invoked_subcommand is None:
        _run_dashboard(host, port)
