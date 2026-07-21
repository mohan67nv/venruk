"""MRP-07 / IF IS5 — Postgres RLS and schema migration tests."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.trust.tenant import TenantIsolationGuard


def test_migration_contains_rls_policy() -> None:
    migration = Path("migrations/versions/0002_intelligence_store.py").read_text(encoding="utf-8")
    assert "tenant_isolation" in migration
    assert "ENABLE ROW LEVEL SECURITY" in migration
    assert "venruk_scans" in migration
    assert "idx_venruk_scans_created_at" in migration


def test_tenant_guard_denies_cross_tenant() -> None:
    guard = TenantIsolationGuard()
    with pytest.raises(PermissionError):
        guard.check("tenant-a", "tenant-b")
