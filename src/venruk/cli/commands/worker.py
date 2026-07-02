"""P6-4 — background worker cell entry point."""
from __future__ import annotations

import time

import typer
from rich.console import Console

app = typer.Typer(help="Background job worker (P6-4)")
console = Console()


@app.command("run")
def worker_run(
    poll_interval: float = typer.Option(1.0, "--poll-interval", help="Seconds between dequeues."),
    once: bool = typer.Option(False, "--once", help="Process one job and exit."),
) -> None:
    """Dequeue and execute intelligence jobs (scan, analyze, snapshot)."""
    from venruk.app.job_orchestrator import get_job_orchestrator

    orchestrator = get_job_orchestrator()
    console.print("[cyan]Venruk worker started[/cyan] (consumer mode expected)")

    while True:
        record = orchestrator.run_worker_once(timeout=poll_interval)
        if record is not None:
            console.print(
                f"[green]Processed[/green] {record.job_id} "
                f"type={record.job_type} status={record.status.value}"
            )
        if once:
            break
        if record is None:
            time.sleep(poll_interval)
