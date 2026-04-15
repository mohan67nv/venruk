"""IDE integration adapters — reuse Review objects and renderers."""
from __future__ import annotations

from enum import Enum
from typing import Any

from venruk.workspace.models import EngineeringWorkspace
from venruk.workflow import RenderTarget, render_review


class IDEClient(str, Enum):
    VSCODE = "vscode"
    JETBRAINS = "jetbrains"
    CURSOR = "cursor"
    REST = "rest"
    CLI = "cli"


def render_for_ide(
    workspace: EngineeringWorkspace,
    client: IDEClient,
) -> str | dict[str, Any]:
    """Render workspace review for an IDE client — no IDE-specific intelligence."""
    if workspace.review is None:
        return {"status": "no_review", "workspace_id": workspace.workspace_id}

    review = workspace.review
    if client == IDEClient.CLI:
        return render_review(review, RenderTarget.CLI)
    if client in (IDEClient.VSCODE, IDEClient.JETBRAINS, IDEClient.CURSOR):
        payload = render_review(review, RenderTarget.IDE)
        return {
            "client": client.value,
            "workspace_id": workspace.workspace_id,
            "content_hash": workspace.content_hash,
            "diagnostics": payload.get("diagnostics", []),
            "status": payload.get("status"),
        }
    if client == IDEClient.REST:
        return {
            "api_version": "workspace/ide/1.0",
            "workspace_id": workspace.workspace_id,
            "review": render_review(review, RenderTarget.REST),
        }
    raise ValueError(f"Unsupported IDE client: {client.value}")
