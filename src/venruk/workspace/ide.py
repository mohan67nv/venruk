"""IDE integration — ScanReport and View DTO surfaces only."""
from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any

from venruk.projections.personas import PersonaKind


class IDEClient(str, Enum):
    VSCODE = "vscode"
    JETBRAINS = "jetbrains"
    CURSOR = "cursor"
    REST = "rest"
    CLI = "cli"


def render_for_ide_workspace(
    workspace: Any,
    client: IDEClient | str,
    *,
    persona: PersonaKind | str = PersonaKind.REPO,
) -> str | dict[str, Any]:
    """Render IDE payload from an existing workspace (ScanReport + View DTO)."""
    from venruk.app.face_service import FaceService
    from venruk.contracts.scan_report.exporter import export_scan_report
    from venruk.contracts.snapshot import IntelligenceSnapshot
    from venruk.intelligence.services.bundle import derive_intelligence
    from venruk.reports.scan_report_renderer import generate_from_scan_report

    target = client if isinstance(client, IDEClient) else IDEClient(client)
    intel = derive_intelligence(workspace)
    snapshot = IntelligenceSnapshot.from_workspace(workspace)
    report = export_scan_report(snapshot, workspace, intel)

    if target == IDEClient.CLI:
        return generate_from_scan_report(report, format="terminal")

    view = FaceService().render_persona(workspace, persona, intelligence=intel)
    if target in (IDEClient.VSCODE, IDEClient.JETBRAINS, IDEClient.CURSOR):
        return {
            "client": target.value,
            "schema_version": report.schema_version,
            "snapshot_id": report.snapshot_id,
            "content_hash": workspace.content_hash,
            "summary": report.summary,
            "view": view,
            "diagnostics": _diagnostics_from_view(view),
        }
    if target == IDEClient.REST:
        return {
            "api_version": "workspace/ide/2.0",
            "report": report.to_dict(),
            "view": view,
        }
    raise ValueError(f"Unsupported IDE client: {target.value}")


def render_for_ide(
    project_root: Path | str,
    client: IDEClient | str,
    *,
    persona: PersonaKind | str = PersonaKind.REPO,
) -> str | dict[str, Any]:
    """Render IDE payload from ScanReport + persona View DTO."""
    from venruk.app.face_service import FaceService
    from venruk.reports.scan_report_renderer import generate_from_scan_report

    root = Path(project_root).resolve()
    bundle = FaceService().build(root, persist=False, persona=persona)
    view = FaceService().render_persona(bundle.workspace, persona, intelligence=bundle.intelligence)
    report = bundle.report

    if client == IDEClient.CLI:
        return generate_from_scan_report(report, format="terminal")

    if client in (IDEClient.VSCODE, IDEClient.JETBRAINS, IDEClient.CURSOR):
        return {
            "client": client.value if isinstance(client, IDEClient) else str(client),
            "schema_version": report.schema_version,
            "snapshot_id": report.snapshot_id,
            "content_hash": bundle.workspace.content_hash,
            "summary": report.summary,
            "view": view,
            "diagnostics": _diagnostics_from_view(view),
        }

    if client == IDEClient.REST:
        return {
            "api_version": "workspace/ide/2.0",
            "report": report.to_dict(),
            "view": view,
        }

    raise ValueError(f"Unsupported IDE client: {client}")


def _diagnostics_from_view(view: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for w in view.get("widgets", []):
        if w.get("type") in ("critical", "high", "findings", "risk"):
            out.append({"source": "venruk", "widget": w.get("type"), "data": w})
    return out
