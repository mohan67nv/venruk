"""MRP-12 / IF IS12 — security hardening controls."""
from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from venruk.plugins.loader import plugin_allowlist, plugin_trust_mode, load_plugins
from venruk.plugins.registry import PluginRegistry
from venruk.sbom.export import (
    DEFAULT_SBOM_RETENTION_DAYS,
    apply_sbom_retention,
    enforce_sbom_size_limit,
)
from venruk.trust.encryption import DevXorKmsProvider, envelope_encrypt, production_encryption_required


def test_production_blocks_xor_encryption(monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCTION", "1")
    assert production_encryption_required()
    with pytest.raises(RuntimeError, match="KmsProvider"):
        envelope_encrypt(b"secret", "key-1")


def test_dev_xor_kms_roundtrip(monkeypatch) -> None:
    monkeypatch.delenv("VENRUK_PRODUCTION", raising=False)
    kms = DevXorKmsProvider()
    blob = kms.encrypt(b"payload", "dev-key")
    assert kms.decrypt(blob, "dev-key") == b"payload"


def test_sbom_size_limit() -> None:
    with pytest.raises(ValueError, match="exceeds"):
        enforce_sbom_size_limit("x" * (50 * 1024 * 1024 + 1), max_bytes=1024)


def test_sbom_retention_deletes_old_files(tmp_path: Path) -> None:
    old = tmp_path / "old.cdx.json"
    old.write_text("{}", encoding="utf-8")
    old_time = datetime.now(UTC) - timedelta(days=DEFAULT_SBOM_RETENTION_DAYS + 1)
    os.utime(old, (old_time.timestamp(), old_time.timestamp()))
    new = tmp_path / "new.cdx.json"
    new.write_text("{}", encoding="utf-8")
    deleted = apply_sbom_retention(tmp_path, retention_days=DEFAULT_SBOM_RETENTION_DAYS)
    assert deleted == 1
    assert not old.exists()
    assert new.exists()


def test_plugin_enterprise_allowlist_skips_unlisted(monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PLUGIN_TRUST_MODE", "enterprise")
    monkeypatch.setenv("VENRUK_PLUGIN_ALLOWLIST", "allowed-only")
    registry = PluginRegistry()
    ep = MagicMock()
    ep.name = "blocked-plugin"
    monkeypatch.setattr(
        "venruk.plugins.loader.entry_points",
        lambda group: [ep] if group == "venruk.plugins" else [],
    )
    load_plugins(registry)
    assert registry.count == 0
    ep.load.assert_not_called()
    assert plugin_trust_mode() == "enterprise"
    assert "allowed-only" in plugin_allowlist()
