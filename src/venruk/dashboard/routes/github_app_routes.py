"""P-08 Wave 4 — GitHub App webhook BFF (PR-01)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request

from venruk.integrations.github_app.handler import GitHubAppHandler


def register_github_app_routes(app: FastAPI, project_root: Path | str) -> None:
    root = Path(project_root).resolve()
    handler = GitHubAppHandler(root)

    @app.post("/v1/api/integrations/github/webhook")
    async def github_app_webhook(
        request: Request,
        x_github_event: str | None = Header(default=None, alias="X-GitHub-Event"),
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
    ) -> dict[str, Any]:
        if x_github_event != "pull_request":
            raise HTTPException(status_code=400, detail="Unsupported GitHub event")
        payload = await request.json()
        tier = (x_venruk_tier or "pro").lower()
        result = handler.handle_pull_request(payload, billing_tier=tier)
        return {
            "status": "ok" if not result.error else "skipped",
            "event": result.event,
            "action": result.action,
            "published": result.published,
            "check_published": result.check_published,
            "review_id": result.review_id,
            "error": result.error,
        }
