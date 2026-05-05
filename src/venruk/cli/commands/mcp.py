"""MCP server CLI (Phase 2C.4)."""
from __future__ import annotations

import typer

app = typer.Typer(help="Model Context Protocol server for Venruk")


@app.command("serve")
def serve_stdio() -> None:
    """Start stdio MCP server (JSON-RPC over stdin/stdout)."""
    from venruk.integrations.mcp_server import run_stdio_server

    run_stdio_server()
