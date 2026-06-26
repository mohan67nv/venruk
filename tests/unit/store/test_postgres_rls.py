"""PostgreSQL RLS and tenant isolation tests (TF-5)."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.trust.tenant import TenantContext, TenantIsolationGuard


class TestTenantIsolationGuard:
    def test_same_tenant_passes(self):
        TenantIsolationGuard().check("tenant-a", "tenant-a")

    def test_cross_tenant_raises(self):
        with pytest.raises(PermissionError, match="Tenant isolation violation"):
            TenantIsolationGuard().check("tenant-a", "tenant-b")


class TestPostgreSQLStoreIsolation:
    def test_check_tenant_access_blocks_cross_tenant(self, tmp_path: Path):
        from venruk.store._filesystem import FilesystemStore
        from venruk.store._postgres import PostgreSQLStore

        FilesystemStore.init(tmp_path)
        store = PostgreSQLStore(tmp_path, tenant=TenantContext(tenant_id="alpha"))
        with pytest.raises(PermissionError):
            store.check_tenant_access("beta")

    def test_filesystem_fallback_without_database_url(self, tmp_path: Path):
        from venruk.store._filesystem import FilesystemStore
        from venruk.store._postgres import PostgreSQLStore

        store = PostgreSQLStore.init(tmp_path, tenant=TenantContext(tenant_id="default"))
        assert store._database_url == ""

    def test_schema_sql_enables_rls(self):
        from venruk.store._postgres import PostgreSQLStore

        source = Path(__import__("inspect").getfile(PostgreSQLStore)).read_text()
        assert "ENABLE ROW LEVEL SECURITY" in source
        assert "tenant_id" in source
