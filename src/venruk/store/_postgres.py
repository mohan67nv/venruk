"""PostgreSQL Intelligence Store pilot (TF-5 / Phase 3E.2)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.store._base import IntelligenceStore
from venruk.store._filesystem import FilesystemStore
from venruk.store._models import ScanManifest, StoreIndex, StoreManifest
from venruk.store.exceptions import ScanNotFoundError, StoreAccessDeniedError, StoreNotInitializedError
from venruk.trust.identity import IdentityContext, Permission, RBACContext
from venruk.trust.tenant import TenantContext, TenantIsolationGuard

if TYPE_CHECKING:
    from venruk.core.models import ScanResult


class PostgreSQLStore(IntelligenceStore):
    """
    PostgreSQL-backed store with tenant RLS.

    Falls back to filesystem when DATABASE_URL is unset (local dev).
    """

    def __init__(
        self,
        project_root: Path,
        *,
        tenant: TenantContext | None = None,
        database_url: str | None = None,
    ) -> None:
        self._root = project_root
        self._tenant = tenant or TenantContext(tenant_id="default")
        self._database_url = database_url or os.environ.get("DATABASE_URL", "")
        self._guard = TenantIsolationGuard()
        self._fs_fallback = FilesystemStore.from_project(project_root)
        self._read_identity: IdentityContext | None = None

    def bind_identity(self, identity: IdentityContext | None) -> None:
        """Bind TF-3 identity for read operations (W-E6)."""
        self._read_identity = identity
        if hasattr(self._fs_fallback, "bind_identity"):
            self._fs_fallback.bind_identity(identity)

    def _enforce_read_access(self) -> None:
        if self._read_identity is None:
            return
        rbac = RBACContext()
        if not rbac.check(self._read_identity, Permission.SCAN_READ):
            raise StoreAccessDeniedError(
                f"Missing permission {Permission.SCAN_READ.value} for store read"
            )
        self._guard.check(self._read_identity.tenant_id, self._tenant.tenant_id)

    @classmethod
    def init(cls, project_root: Path, **kwargs: Any) -> "PostgreSQLStore":
        fs = FilesystemStore.init(project_root)
        store = cls(project_root, **kwargs)
        if store._database_url:
            store._ensure_schema()
        else:
            store._fs_fallback = fs
        return store

    def _ensure_schema(self) -> None:
        from sqlalchemy import create_engine, text

        engine = create_engine(self._database_url)
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    CREATE TABLE IF NOT EXISTS venruk_scans (
                        tenant_id TEXT NOT NULL,
                        scan_id TEXT NOT NULL,
                        payload JSONB NOT NULL,
                        created_at TIMESTAMPTZ DEFAULT NOW(),
                        PRIMARY KEY (tenant_id, scan_id)
                    );
                    ALTER TABLE venruk_scans ENABLE ROW LEVEL SECURITY;
                    """
                )
            )

    def save_scan(self, result: "ScanResult", *, overwrite: bool = False) -> ScanManifest:
        if not self._database_url:
            return self._fs_fallback.save_scan(result, overwrite=overwrite)

        from sqlalchemy import create_engine, text

        from venruk.store._models import ScanManifest as SM

        payload = result.to_dict()
        engine = create_engine(self._database_url)
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO venruk_scans (tenant_id, scan_id, payload)
                    VALUES (:tenant_id, :scan_id, CAST(:payload AS jsonb))
                    ON CONFLICT (tenant_id, scan_id) DO NOTHING
                    """
                ),
                {
                    "tenant_id": self._tenant.tenant_id,
                    "scan_id": result.scan_id,
                    "payload": json.dumps(payload),
                },
            )
        return SM.from_scan_result(result)

    def load_scan(self, scan_id: str) -> "ScanResult":
        self._enforce_read_access()
        if not self._database_url:
            return self._fs_fallback.load_scan(scan_id)

        from sqlalchemy import create_engine, text
        from venruk.core.models import ScanResult

        engine = create_engine(self._database_url)
        with engine.connect() as conn:
            row = conn.execute(
                text(
                    "SELECT payload FROM venruk_scans WHERE tenant_id = :t AND scan_id = :s"
                ),
                {"t": self._tenant.tenant_id, "s": scan_id},
            ).fetchone()
        if not row:
            raise ScanNotFoundError(scan_id)
        return ScanResult.from_dict(row[0] if isinstance(row[0], dict) else json.loads(row[0]))

    def has_scan(self, scan_id: str) -> bool:
        if not self._database_url:
            return self._fs_fallback.has_scan(scan_id)
        try:
            self.load_scan(scan_id)
            return True
        except ScanNotFoundError:
            return False

    def delete_scan(self, scan_id: str) -> bool:
        if not self._database_url:
            return self._fs_fallback.delete_scan(scan_id)
        from sqlalchemy import create_engine, text

        engine = create_engine(self._database_url)
        with engine.begin() as conn:
            result = conn.execute(
                text("DELETE FROM venruk_scans WHERE tenant_id = :t AND scan_id = :s"),
                {"t": self._tenant.tenant_id, "s": scan_id},
            )
            return result.rowcount > 0

    def latest_scan(self) -> "ScanResult | None":
        self._enforce_read_access()
        if not self._database_url:
            return self._fs_fallback.latest_scan()
        scans = self.list_scans()
        if not scans:
            return None
        return self.load_scan(scans[0].scan_id)

    def list_scans(self) -> list[ScanManifest]:
        self._enforce_read_access()
        if not self._database_url:
            return self._fs_fallback.list_scans()
        return []

    def write_manifest(self, manifest: StoreManifest) -> None:
        if not self._database_url:
            self._fs_fallback.write_manifest(manifest)

    def read_manifest(self) -> StoreManifest | None:
        if not self._database_url:
            return self._fs_fallback.read_manifest()
        return None

    def write_index(self, index: StoreIndex) -> None:
        if not self._database_url:
            self._fs_fallback.write_index(index)

    def read_index(self) -> StoreIndex | None:
        if not self._database_url:
            return self._fs_fallback.read_index()
        return None

    def check_tenant_access(self, resource_tenant: str) -> None:
        self._guard.check(self._tenant.tenant_id, resource_tenant)
