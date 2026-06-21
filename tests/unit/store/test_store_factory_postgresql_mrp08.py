"""MRP-08 / IF IS5 — StoreFactory postgresql backend resolution."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from venruk.store import StoreFactory


def test_registered_backends_include_postgresql() -> None:
    assert "postgresql" in StoreFactory.registered_backends()


def test_resolve_postgresql_verifies_schema(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VENRUK_STORE_BACKEND", "postgresql")
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/venruk")

    mock_store = MagicMock()
    mock_store._database_url = "postgresql://localhost/venruk"
    with patch("venruk.store._postgres.PostgreSQLStore", return_value=mock_store):
        store = StoreFactory.resolve(tmp_path)

    mock_store._verify_schema.assert_called_once()
    assert store is mock_store


def test_create_unknown_backend_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unknown store backend"):
        StoreFactory.create(tmp_path, backend="oracle_db")
