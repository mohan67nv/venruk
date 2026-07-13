"""SaaS tenant persistence — MRP-10 / IF IS10."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.saas.models import SSOSession, Tenant


class TenantPersistence:
    """File-backed tenant store (Postgres tables via Alembic 0003 for production)."""

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict[str, Any]:
        if not self._path.exists():
            return {"tenants": {}, "sso_sessions": {}}
        return json.loads(self._path.read_text(encoding="utf-8"))

    def save(self, data: dict[str, Any]) -> None:
        self._path.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")

    def list_tenants(self) -> list[Tenant]:
        raw = self.load().get("tenants", {})
        tenants: list[Tenant] = []
        for item in raw.values():
            tenants.append(
                Tenant(
                    tenant_id=item["tenant_id"],
                    name=item["name"],
                    region=item.get("region", "us-east-1"),
                    sso_provider=item.get("sso_provider", ""),
                    sso_configured=bool(item.get("sso_configured", False)),
                    data_residency=item.get("data_residency", "us"),
                    created_at=datetime.fromisoformat(item.get("created_at", datetime.now(UTC).isoformat())),
                    metadata=item.get("metadata", {}),
                )
            )
        return tenants

    def upsert_tenant(self, tenant: Tenant) -> None:
        data = self.load()
        data.setdefault("tenants", {})[tenant.tenant_id] = {
            "tenant_id": tenant.tenant_id,
            "name": tenant.name,
            "region": tenant.region,
            "sso_provider": tenant.sso_provider,
            "sso_configured": tenant.sso_configured,
            "data_residency": tenant.data_residency,
            "created_at": tenant.created_at.isoformat(),
            "metadata": tenant.metadata,
        }
        self.save(data)

    def save_sso_session(self, session: SSOSession) -> None:
        data = self.load()
        data.setdefault("sso_sessions", {})[session.subject] = {
            "tenant_id": session.tenant_id,
            "subject": session.subject,
            "provider": session.provider,
            "id_token_hash": session.id_token_hash,
            "authenticated_at": session.authenticated_at.isoformat(),
        }
        self.save(data)

    def list_sso_sessions(self) -> list[SSOSession]:
        raw = self.load().get("sso_sessions", {})
        sessions: list[SSOSession] = []
        for item in raw.values():
            sessions.append(
                SSOSession(
                    tenant_id=item["tenant_id"],
                    subject=item["subject"],
                    provider=item["provider"],
                    id_token_hash=item["id_token_hash"],
                    authenticated_at=datetime.fromisoformat(item["authenticated_at"]),
                )
            )
        return sessions

    def get_sso_session(self, subject: str) -> SSOSession | None:
        item = self.load().get("sso_sessions", {}).get(subject)
        if not item:
            return None
        return SSOSession(
            tenant_id=item["tenant_id"],
            subject=item["subject"],
            provider=item["provider"],
            id_token_hash=item["id_token_hash"],
            authenticated_at=datetime.fromisoformat(item["authenticated_at"]),
        )

    def delete_sso_session(self, subject: str) -> bool:
        data = self.load()
        sessions = data.get("sso_sessions", {})
        if subject not in sessions:
            return False
        del sessions[subject]
        data["sso_sessions"] = sessions
        self.save(data)
        return True


def default_persistence_path() -> Path | None:
    override = os.environ.get("VENRUK_SAAS_PERSIST_PATH")
    if override:
        return Path(override)
    return None
