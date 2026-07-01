"""PostgreSQL Intelligence Store (Wave B / IF IS1 — engine pooling, list_scans, indexes)."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import TYPE_CHECKING, Any

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.pool import QueuePool

from venruk.store._base import IntelligenceStore
from venruk.store._filesystem import FilesystemStore
from venruk.store._models import ScanManifest, StoreIndex, StoreManifest
from venruk.store.exceptions import (
    ScanAlreadyExistsError,
    ScanNotFoundError,
    StoreAccessDeniedError,
    StoreNotInitializedError,
)
from venruk.trust.identity import IdentityContext, Permission, RBACContext
from venruk.trust.tenant import TenantContext, TenantIsolationGuard
from venruk.utils.logger import get_logger

if TYPE_CHECKING:
    from venruk.core.models import ScanResult

logger = get_logger(__name__)

_POOL_SIZE = int(os.environ.get("VENRUK_DB_POOL_SIZE", "5"))
_MAX_OVERFLOW = int(os.environ.get("VENRUK_DB_MAX_OVERFLOW", "10"))
_POOL_RECYCLE = int(os.environ.get("VENRUK_DB_POOL_RECYCLE", "3600"))


class PostgreSQLStore(IntelligenceStore):
    """PostgreSQL-backed store with shared engine pool, list_scans, and created_at index."""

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
        self._engine: Engine | None = None

    def _get_engine(self) -> Engine:
        if self._engine is None:
            self._engine = create_engine(
                self._database_url,
                poolclass=QueuePool,
                pool_size=_POOL_SIZE,
                max_overflow=_MAX_OVERFLOW,
                pool_recycle=_POOL_RECYCLE,
                pool_pre_ping=True,
            )
        return self._engine

    def dispose(self) -> None:
        if self._engine is not None:
            self._engine.dispose()
            self._engine = None

    def __enter__(self) -> "PostgreSQLStore":
        return self

    def __exit__(self, *args: Any) -> None:
        self.dispose()

    def bind_identity(self, identity: IdentityContext | None) -> None:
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
            store._verify_schema()
        else:
            store._fs_fallback = fs
        return store

    def _verify_schema(self) -> None:
        """Ensure Alembic migration 0002 has been applied — no ad hoc DDL."""
        engine = self._get_engine()
        with engine.connect() as conn:
            self._with_tenant(conn)
            row = conn.execute(
                text(
                    """
                    SELECT 1 FROM information_schema.tables
                    WHERE table_schema = current_schema()
                      AND table_name = 'venruk_scans'
                    """
                )
            ).fetchone()
        if not row:
            raise StoreNotInitializedError(
                "venruk_scans table missing — run 'alembic upgrade head' before using PostgreSQL store"
            )

    def _with_tenant(self, conn) -> None:
        conn.execute(
            text("SELECT set_config('venruk.tenant_id', :tenant_id, false)"),
            {"tenant_id": self._tenant.tenant_id},
        )

    def save_scan(self, result: "ScanResult", *, overwrite: bool = False) -> ScanManifest:
        if not self._database_url:
            return self._fs_fallback.save_scan(result, overwrite=overwrite)

        from venruk.store._models import ScanManifest as SM

        engine = self._get_engine()
        payload_json = json.dumps(result.to_dict())
        with engine.begin() as conn:
            self._with_tenant(conn)
            if not overwrite:
                existing = conn.execute(
                    text("SELECT 1 FROM venruk_scans WHERE tenant_id = :t AND scan_id = :s"),
                    {"t": self._tenant.tenant_id, "s": result.scan_id},
                ).fetchone()
                if existing:
                    raise ScanAlreadyExistsError(result.scan_id)

            conn.execute(
                text(
                    """
                    INSERT INTO venruk_scans (tenant_id, scan_id, payload)
                    VALUES (:tenant_id, :scan_id, CAST(:payload AS jsonb))
                    """
                ),
                {
                    "tenant_id": self._tenant.tenant_id,
                    "scan_id": result.scan_id,
                    "payload": payload_json,
                },
            )
        return SM.from_scan_result(result)

    def load_scan(self, scan_id: str) -> "ScanResult":
        self._enforce_read_access()
        if not self._database_url:
            return self._fs_fallback.load_scan(scan_id)

        from venruk.core.models import ScanResult

        engine = self._get_engine()
        with engine.connect() as conn:
            self._with_tenant(conn)
            row = conn.execute(
                text(
                    "SELECT payload FROM venruk_scans WHERE tenant_id = :t AND scan_id = :s"
                ),
                {"t": self._tenant.tenant_id, "s": scan_id},
            ).fetchone()
        if not row:
            raise ScanNotFoundError(scan_id)
        payload = row[0]
        return ScanResult.from_dict(payload if isinstance(payload, dict) else json.loads(payload))

    def has_scan(self, scan_id: str) -> bool:
        if not self._database_url:
            return self._fs_fallback.has_scan(scan_id)
        engine = self._get_engine()
        with engine.connect() as conn:
            self._with_tenant(conn)
            row = conn.execute(
                text("SELECT 1 FROM venruk_scans WHERE tenant_id = :t AND scan_id = :s"),
                {"t": self._tenant.tenant_id, "s": scan_id},
            ).fetchone()
        return row is not None

    def delete_scan(self, scan_id: str) -> bool:
        if not self._database_url:
            return self._fs_fallback.delete_scan(scan_id)
        engine = self._get_engine()
        with engine.begin() as conn:
            self._with_tenant(conn)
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
        engine = self._get_engine()
        with engine.connect() as conn:
            self._with_tenant(conn)
            rows = conn.execute(
                text(
                    """
                    SELECT tenant_id, scan_id, payload
                    FROM venruk_scans
                    WHERE tenant_id = :t
                    ORDER BY created_at DESC
                    """
                ),
                {"t": self._tenant.tenant_id},
            ).fetchall()
        manifests: list[ScanManifest] = []
        for row in rows:
            payload = row[2]
            data = payload if isinstance(payload, dict) else json.loads(payload)
            try:
                from venruk.core.models import ScanResult
                result = ScanResult.from_dict(data)
                manifests.append(ScanManifest.from_scan_result(result))
            except Exception:
                logger.warning("list_scans_skip_row", scan_id=row[1], error=str(Exception))
        return manifests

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