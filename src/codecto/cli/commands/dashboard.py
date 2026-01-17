import typer
import uvicorn
from rich.console import Console

app = typer.Typer(help="Enterprise Dashboard commands")
console = Console()

@app.command("start")
def start_dashboard(
    host: str = typer.Option("127.0.0.1", "--host", help="Host IP to bind to"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to bind to")
):
    """
    Start the CodeCTO Enterprise Dashboard locally.
    """
    console.print(f"🚀 [bold green]Starting CodeCTO Dashboard on http://{host}:{port}[/bold green]")
    try:
        # We run the FastAPI app using uvicorn
        uvicorn.run("codecto.dashboard.server:app", host=host, port=port, log_level="info")
    except ImportError:
        console.print("[bold red]Error:[/bold red] FastAPI and uvicorn are required for the dashboard. Run `uv pip install fastapi uvicorn`.")

# Expose a default callback so `codecto dashboard` runs start
@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    if ctx.invoked_subcommand is None:
        # If just `codecto dashboard` is run, default to `start`
        start_dashboard("127.0.0.1", 8000)
