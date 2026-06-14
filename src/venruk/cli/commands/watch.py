"""
venruk watch — continuous watch mode (Y36 ContinuousIntelligenceEngine).

Monitors the file system for changes and triggers incremental scans.
SLO: workspace update within 5 seconds of file save.

Usage:
  venruk watch
  venruk watch --port 8000
  venruk watch --since HEAD
"""

from __future__ import annotations

import asyncio
import time
from pathlib import Path
from typing import Optional

import typer
from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from venruk.cli.output.console import print_error, print_findings, print_scores, print_summary
from venruk.core.orchestrator import Orchestrator
from venruk.pipeline.continuous import ContinuousIntelligenceEngine
from venruk.utils.logger import setup_logging
from venruk.cli.output.console import console

watch_app = typer.Typer(name="watch", help="Watch project for changes and scan instantly (SLO: 5 s).")


class ScanEventHandler(FileSystemEventHandler):
    """Handles file system events and triggers incremental scans via ContinuousIntelligenceEngine."""

    def __init__(
        self,
        root_path: Path,
        engine: ContinuousIntelligenceEngine,
        *,
        since_ref: str = "",
    ) -> None:
        self.root_path = root_path
        self._engine = engine
        self._since_ref = since_ref
        self._last_scan = 0.0
        self._debounce_seconds = 2.0

    def on_modified(self, event: FileSystemEvent) -> None:
        self._handle_event(event)

    def on_created(self, event: FileSystemEvent) -> None:
        self._handle_event(event)

    def _handle_event(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return

        path_str = str(event.src_path)

        if (
            "/.git/" in path_str
            or "/__pycache__/" in path_str
            or "/node_modules/" in path_str
            or "/.venv/" in path_str
        ):
            return

        now = time.time()
        if now - self._last_scan < self._debounce_seconds:
            return

        self._last_scan = now
        changed = Path(path_str)
        console.print(
            f"\n[bold blue]File changed:[/bold blue] {changed.name} — triggering incremental scan..."
        )

        # Notify the ContinuousIntelligenceEngine (patch + SLO measurement)
        try:
            asyncio.run(self._engine.notify_changed([changed]))
            status = self._engine.status
            slo_tag = (
                "[bold red]SLO VIOLATED[/bold red]"
                if status.slo_violated
                else "[green]SLO OK[/green]"
            )
            console.print(
                f"[bold green]Patch {status.last_patch_id}[/bold green] "
                f"({status.last_scan_ms:.0f} ms) {slo_tag}"
            )
        except Exception as e:
            print_error(f"Incremental scan failed: {e}")

        # Also run a full scan for terminal output
        try:
            orchestrator = Orchestrator(root_path=self.root_path)
            result = orchestrator.run()
            console.print(f"[bold green]Full scan at {time.strftime('%H:%M:%S')}[/bold green]")
            print_scores(result)
            print_findings(result)
            print_summary(result)
        except Exception as e:
            print_error(f"Full scan failed: {e}")


@watch_app.callback(invoke_without_command=True)
def watch(
    path: Path = typer.Argument(
        default=Path("."),
        help="Project directory to watch.",
        exists=True,
        dir_okay=True,
        file_okay=False,
    ),
    port: Optional[int] = typer.Option(
        None, "--port", help="Expose SSE live-status on this port (e.g. 8000)."
    ),
    since: Optional[str] = typer.Option(
        None, "--since", help="Only report findings introduced since this git ref (e.g. HEAD)."
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging."),
) -> None:
    """
    Start continuous watch mode (Y36 Ambient Continuous Intelligence).

    Monitors your project for changes and automatically triggers a fast
    incremental scan every time a file is saved.
    SLO: workspace update within 5 seconds of file save.
    """
    setup_logging(verbose=verbose)

    root_path = path.resolve()
    engine = ContinuousIntelligenceEngine(root_path)

    console.print(f"[bold cyan]Venruk Watch Mode started on {root_path}[/bold cyan]")
    if since:
        console.print(f"  [dim]Filtering: changes since {since}[/dim]")
    if port:
        console.print(f"  [dim]SSE live-status: http://localhost:{port}/v1/api/workspace/live-status[/dim]")
    console.print("Waiting for file changes... (Press Ctrl+C to stop)")

    asyncio.run(engine.start())

    event_handler = ScanEventHandler(root_path, engine, since_ref=since or "")
    observer = Observer()
    observer.schedule(event_handler, str(root_path), recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        console.print("\n[bold yellow]Stopping watch mode...[/bold yellow]")

    observer.join()
