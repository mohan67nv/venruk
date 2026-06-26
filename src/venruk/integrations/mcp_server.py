"""MCP integration surface for Venruk Intelligence API (Phase 2C.4)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def mcp_tool_catalog() -> list[dict[str, Any]]:
    """Tool descriptors for MCP clients."""
    return [
        {
            "name": "venruk_health",
            "description": "Check Venruk API health",
            "input_schema": {"type": "object", "properties": {}},
        },
        {
            "name": "venruk_latest_scan",
            "description": "Load latest scan summary from Intelligence Store",
            "input_schema": {
                "type": "object",
                "properties": {"project_root": {"type": "string", "default": "."}},
            },
        },
        {
            "name": "venruk_fleet_health",
            "description": "Fleet registry health summary",
            "input_schema": {
                "type": "object",
                "properties": {"project_root": {"type": "string", "default": "."}},
            },
        },
        {
            "name": "venruk_policy_evaluate",
            "description": "Evaluate policy against latest stored scan",
            "input_schema": {
                "type": "object",
                "properties": {"project_root": {"type": "string", "default": "."}},
            },
        },
    ]


def invoke_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    """Execute an MCP tool by name."""
    args = arguments or {}
    root = Path(args.get("project_root", ".")).resolve()

    if name == "venruk_health":
        return {"status": "ok", "service": "venruk-mcp"}

    if name == "venruk_latest_scan":
        from venruk.intelligence.context import IntelligenceContextProvider
        from venruk.store import StoreFactory

        store = StoreFactory.resolve(root)
        load = IntelligenceContextProvider(store).load_latest()
        if not load.ok or load.context is None:
            return {"error": load.message}
        r = load.context.scan_result
        return {
            "scan_id": r.scan_id,
            "project_name": r.project_name,
            "finding_count": len(r.findings),
            "critical": r.critical_count,
            "high": r.high_count,
        }

    if name == "venruk_fleet_health":
        from venruk.fleet.persistence import default_registry_path, load_fleet_registry

        path = default_registry_path(root)
        if not path.exists():
            return {"error": "Fleet registry not found"}
        fabric = load_fleet_registry(path)
        return {
            "repository_count": len(fabric.repositories()),
            "organization_id": fabric.organization_memory.organization_id,
        }

    if name == "venruk_policy_evaluate":
        from venruk.intelligence.context import IntelligenceContextProvider
        from venruk.policy.engine import PolicyEngine
        from venruk.store import StoreFactory

        store = StoreFactory.resolve(root)
        load = IntelligenceContextProvider(store).load_latest()
        if not load.ok or load.context is None:
            return {"error": load.message}
        evals = PolicyEngine().evaluate_scan(load.context.scan_result)
        return {
            "verdicts": [
                {"verdict": e.verdict.value, "rule": e.rule_id, "message": e.message}
                for e in evals
            ]
        }

    return {"error": f"Unknown tool: {name}"}


def run_stdio_server() -> None:
    """Minimal JSON-RPC stdio loop for MCP-style clients."""
    import sys

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        method = req.get("method", "")
        req_id = req.get("id")
        if method == "tools/list":
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": mcp_tool_catalog()}}
        elif method == "tools/call":
            params = req.get("params", {})
            result = invoke_tool(params.get("name", ""), params.get("arguments"))
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {"content": result}}
        elif method == "initialize":
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"protocolVersion": "2024-11-05", "serverInfo": {"name": "venruk-mcp"}},
            }
        else:
            resp = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": method}}
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()
