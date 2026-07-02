"""FND5 — notifications, webhooks, shortcuts, brief scheduler routes."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from venruk.dashboard.enterprise import resolve_identity
from venruk.platform.brief_scheduler import WeeklyBriefScheduler
from venruk.platform.keyboard_shortcuts import get_keyboard_shortcuts
from venruk.platform.notifications import NotificationEngine, NotificationStore, NotificationTrigger
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope, has_scope


def _require_any_auth(
    authorization: str | None = Header(default=None, alias="Authorization"),
    x_venruk_subject: str | None = Header(default=None, alias="X-Venruk-Subject"),
    x_venruk_roles: str | None = Header(default=None, alias="X-Venruk-Roles"),
    x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
) -> IdentityContext:
    return resolve_identity(
        authorization=authorization,
        x_venruk_subject=x_venruk_subject,
        x_venruk_roles=x_venruk_roles,
        x_venruk_tenant=x_venruk_tenant,
    )


def _require_repo_write(identity: IdentityContext = Depends(_require_any_auth)) -> IdentityContext:
    if not has_scope(identity, Scope.REPO_WRITE):
        raise HTTPException(403, "Missing scope: repo:write")
    return identity


class WebhookRegisterRequest(BaseModel):
    url: str
    triggers: list[str] = []


def register_notification_routes(app: FastAPI, *, project_root: Path) -> None:
    @app.get("/api/workspace/notifications")
    def list_notifications(
        limit: int = 50,
        cursor: str | None = None,
        identity: IdentityContext = Depends(_require_any_auth),
    ) -> dict[str, Any]:
        store = NotificationStore(project_root)
        notifications, next_cursor = store.list_recent(
            tenant_id=identity.tenant_id,
            limit=min(limit, 100),
            cursor=cursor,
        )
        return {
            "status": "ok",
            "notifications": [n.to_dict() for n in notifications],
            "count": len(notifications),
            "next_cursor": next_cursor,
        }

    @app.patch("/api/workspace/notifications/{notification_id}/read")
    def mark_notification_read(
        notification_id: str,
        identity: IdentityContext = Depends(_require_any_auth),
    ) -> dict[str, Any]:
        store = NotificationStore(project_root)
        updated = store.mark_read(notification_id)
        return {"status": "ok", "updated": updated}

    @app.patch("/api/workspace/notifications/read-all")
    def mark_all_notifications_read(
        identity: IdentityContext = Depends(_require_any_auth),
    ) -> dict[str, Any]:
        store = NotificationStore(project_root)
        count = store.mark_all_read(identity.tenant_id)
        return {"status": "ok", "marked_read": count}

    @app.post("/api/webhooks")
    def register_webhook(
        body: WebhookRegisterRequest,
        identity: IdentityContext = Depends(_require_repo_write),
    ) -> dict[str, Any]:
        from venruk.integrations.webhooks import WebhookRegistry

        reg, secret = WebhookRegistry(project_root).register(
            tenant_id=identity.tenant_id,
            url=body.url,
            triggers=body.triggers,
        )
        return {"status": "ok", "webhook": reg.to_dict(), "secret": secret}  # venruk:ignore CC-API-006

    @app.get("/api/webhooks")
    def list_webhooks(
        identity: IdentityContext = Depends(_require_any_auth),
    ) -> dict[str, Any]:
        from venruk.integrations.webhooks import WebhookRegistry

        webhooks = WebhookRegistry(project_root).list_webhooks(identity.tenant_id)
        return {"status": "ok", "webhooks": [w.to_dict() for w in webhooks]}

    @app.delete("/api/webhooks/{webhook_id}")
    def remove_webhook(
        webhook_id: str,
        identity: IdentityContext = Depends(_require_repo_write),
    ) -> dict[str, Any]:
        from venruk.integrations.webhooks import WebhookRegistry

        removed = WebhookRegistry(project_root).unregister(webhook_id)
        return {"status": "ok", "removed": removed}

    @app.get("/api/webhooks/{webhook_id}/logs")
    def webhook_delivery_logs(
        webhook_id: str,
        limit: int = 50,
        identity: IdentityContext = Depends(_require_any_auth),
    ) -> dict[str, Any]:
        from venruk.integrations.webhooks import WebhookRegistry

        logs = WebhookRegistry(project_root).delivery_logs(webhook_id, limit=min(limit, 100))
        return {"status": "ok", "logs": [d.to_dict() for d in logs]}

    @app.get("/api/platform/shortcuts")
    def keyboard_shortcuts() -> dict[str, Any]:
        return {"status": "ok", "shortcuts": get_keyboard_shortcuts()}

    @app.post("/api/workspace/brief/schedule")
    def schedule_brief(
        identity: IdentityContext = Depends(_require_any_auth),
    ) -> dict[str, Any]:
        job = WeeklyBriefScheduler(project_root).schedule_now(identity.tenant_id)
        return {"status": "ok", "job": job.to_dict()}

    @app.get("/api/workspace/brief/history")
    def brief_history(
        identity: IdentityContext = Depends(_require_any_auth),
    ) -> dict[str, Any]:
        jobs = WeeklyBriefScheduler(project_root).list_recent(identity.tenant_id)
        return {"status": "ok", "jobs": [j.to_dict() for j in jobs]}
