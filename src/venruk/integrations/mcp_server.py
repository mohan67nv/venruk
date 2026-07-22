"""MCP integration surface for Venruk Intelligence API (Phase 2C.4)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from venruk.platform.entitlements import EntitlementError, assert_mcp_tool_allowed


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
            "name": "venruk_workspace",
            "description": "Load EngineeringWorkspace aggregate for dashboards and IDE",
            "input_schema": {
                "type": "object",
                "properties": {"project_root": {"type": "string", "default": "."}},
            },
        },
        {
            "name": "venruk_persona",
            "description": "Persona entry (pr/repo/fleet/audit) — ScanReport + View DTO",
            "input_schema": {
                "type": "object",
                "properties": {
                    "project_root": {"type": "string", "default": "."},
                    "persona": {
                        "type": "string",
                        "enum": ["pr", "repo", "fleet", "audit"],
                        "default": "repo",
                    },
                },
            },
        },
        {
            "name": "venruk_scan_report",
            "description": "Export ScanReport v1 — public contract for all external surfaces",
            "input_schema": {
                "type": "object",
                "properties": {
                    "project_root": {"type": "string", "default": "."},
                    "profile": {
                        "type": "string",
                        "enum": ["developer", "security", "executive", "compliance", "minimal"],
                        "default": "developer",
                    },
                },
            },
        },
        {
            "name": "venruk_workspace_view",
            "description": "Render derived View DTO from projection plane (never raw workspace widgets)",
            "input_schema": {
                "type": "object",
                "properties": {
                    "project_root": {"type": "string", "default": "."},
                    "kind": {
                        "type": "string",
                        "enum": [
                            "executive",
                            "engineering",
                            "security",
                            "platform",
                            "fleet",
                            "repository",
                            "trends",
                            "compliance",
                            "policy",
                            "pull_request",
                        ],
                        "default": "engineering",
                    },
                },
            },
        },
        {
            "name": "venruk_search",
            "description": "Search EngineeringWorkspace (reviews, findings, policies)",
            "input_schema": {
                "type": "object",
                "properties": {
                    "project_root": {"type": "string", "default": "."},
                    "query": {"type": "string"},
                    "category": {
                        "type": "string",
                        "enum": [
                            "review",
                            "recommendations",
                            "findings",
                            "policies",
                            "workspace",
                        ],
                    },
                    "limit": {"type": "integer", "default": 25},
                },
                "required": ["query"],
            },
        },
        {
            "name": "venruk_explain",
            "description": "Explain a finding from EngineeringWorkspace",
            "input_schema": {
                "type": "object",
                "properties": {
                    "project_root": {"type": "string", "default": "."},
                    "finding_id": {"type": "string"},
                },
                "required": ["finding_id"],
            },
        },
        {
            "name": "venruk_impact",
            "description": "Analyze impact of a finding",
            "input_schema": {
                "type": "object",
                "properties": {
                    "project_root": {"type": "string", "default": "."},
                    "finding_id": {"type": "string"},
                },
                "required": ["finding_id"],
            },
        },
        {
            "name": "venruk_reachability",
            "description": "Reachability summary from workspace",
            "input_schema": {
                "type": "object",
                "properties": {"project_root": {"type": "string", "default": "."}},
            },
        },
        {
            "name": "venruk_policy_evaluate",
            "description": "Evaluate governance policies against the latest scan",
            "input_schema": {
                "type": "object",
                "properties": {"project_root": {"type": "string", "default": "."}},
            },
        },
    ]


def invoke_tool(
    name: str,
    arguments: dict[str, Any] | None = None,
    *,
    tier: str | None = None,
) -> dict[str, Any]:
    """Execute an MCP tool by name."""
    args = arguments or {}
    billing_tier = tier or os.environ.get("VENRUK_BILLING_TIER", "free")
    try:
        assert_mcp_tool_allowed(billing_tier, name)
    except EntitlementError as exc:
        return {"error": exc.detail, "feature": exc.feature, "tier": exc.tier}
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
        from venruk.governance.ci_policy import CIPolicyEngine as PolicyEngine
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

    if name == "venruk_workspace":
        from venruk.app.workspace_service import WorkspaceService
        from venruk.workspace import export_workspace_json

        ws = WorkspaceService().build(root, persist=False, notify_runtime=False)
        return export_workspace_json(ws)

    if name == "venruk_persona":
        from venruk.app.face_service import FaceService
        from venruk.projections.personas import PersonaKind

        persona = args.get("persona", "repo")
        try:
            PersonaKind(persona.lower())
        except ValueError:
            return {"error": f"Unknown persona: {persona}"}
        bundle = FaceService().build(root, persist=False, persona=persona)
        view = FaceService().render_persona(bundle.workspace, persona, intelligence=bundle.intelligence)
        return {
            "report": bundle.report.to_dict(),
            "view": view,
            "diff": bundle.diff.to_dict() if bundle.diff else None,
        }

    if name == "venruk_scan_report":
        from venruk.app.face_service import FaceService
        from venruk.contracts.scan_report.v1 import ReportProfile

        profile = args.get("profile", "developer")
        try:
            prof = ReportProfile(profile)
        except ValueError:
            return {"error": f"Unknown profile: {profile}"}
        bundle = FaceService().build(root, persist=False, report_profile=prof)
        return bundle.report.to_dict()

    if name == "venruk_workspace_view" or name == "venruk_workspace_dashboard":
        from venruk.app.face_service import FaceService

        bundle = FaceService().build(root, persist=False)
        kind = args.get("kind", "engineering")
        return FaceService().render_view(bundle.workspace, kind, intelligence=bundle.intelligence)

    if name == "venruk_search":
        from venruk.search import search_workspace

        query = args.get("query", "")
        categories = [args["category"]] if args.get("category") else None
        return search_workspace(
            query,
            project_root=root,
            categories=categories,
            limit=int(args.get("limit", 25)),
            use_sourcegraph=bool(args.get("use_sourcegraph", False)),
        )

    if name == "venruk_explain":
        from venruk.devtools import explain_finding

        return explain_finding(finding_id=args.get("finding_id", ""), project_root=root)

    if name == "venruk_impact":
        from venruk.devtools import analyze_impact

        return analyze_impact(finding_id=args.get("finding_id", ""), project_root=root)

    if name == "venruk_reachability":
        from venruk.devtools import reachability_summary

        return reachability_summary(project_root=root)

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
