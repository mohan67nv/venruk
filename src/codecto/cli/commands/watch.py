"""
codecto watch — continuous watch mode.

Monitors the file system for changes and triggers incremental scans.
"""

from __future__ import annotations

import time
from pathlib import Path

import typer
from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from codecto.cli.output.console import print_error, print_findings, print_scores, print_summary
from codecto.core.orchestrator import Orchestrator
from codecto.utils.logger import setup_logging
from codecto.cli.output.console import console

watch_app = typer.Typer(name="watch", help="Watch project for changes and scan instantly.")


class ScanEventHandler(FileSystemEventHandler):
    """Handles file system events and triggers scans."""

    def __init__(self, root_path: Path):
        self.root_path = root_path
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
        
        # Ignore common hidden/build directories
        if "/.git/" in path_str or "/__pycache__/" in path_str or "/node_modules/" in path_str or "/.venv/" in path_str:
            return
            
        now = time.time()
        if now - self._last_scan < self._debounce_seconds:
            return
            
        self._last_scan = now
        console.print(f"\n[bold blue]File changed:[/bold blue] {Path(path_str).name} - triggering scan...")
        
        try:
            orchestrator = Orchestrator(root_path=self.root_path)
            # Run a quick scan. In a future iteration, this could be strictly limited to the changed file.
            result = orchestrator.run()
            
            console.clear()
            console.print(f"[bold green]Scan completed at {time.strftime('%H:%M:%S')}[/bold green]")
            print_scores(result)
            print_findings(result)
            print_summary(result)
            
        except Exception as e:
            print_error(f"Scan failed: {e}")


@watch_app.callback(invoke_without_command=True)
def watch(
    path: Path = typer.Argument(
        default=Path("."),
        help="Project directory to watch.",
        exists=True,
        dir_okay=True,
        file_okay=False,
    ),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging."),
) -> None:
    """
    Start the continuous watch mode.
    
    Monitors your project for changes and automatically triggers a fast scan 
    every time a file is saved, providing instant security and quality feedback.
    """
    setup_logging(verbose=verbose)
    
    root_path = path.resolve()
    console.print(f"👀 [bold cyan]CodeCTO Watch Mode started on {root_path}[/bold cyan]")
    console.print("Waiting for file changes... (Press Ctrl+C to stop)")
    
    event_handler = ScanEventHandler(root_path)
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
