"""Account trial + effective entitlements resolution."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from venruk.platform.account_state import (
    AccountRecord,
    AccountStateStore,
    is_trial_active,
    resolve_effective_entitlements,
)


def test_new_account_starts_trial(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_ACCOUNT_STORE", str(tmp_path))
    store = AccountStateStore()
    record = store.load("dev@example.com", "default")
    assert record.trial_started_at
    assert record.trial_ends_at
    assert is_trial_active(record)


def test_effective_entitlements_during_trial(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_ACCOUNT_STORE", str(tmp_path))
    store = AccountStateStore()
    record = store.load("dev@example.com", "default")
    payload = resolve_effective_entitlements(record)
    assert payload["trial_active"] is True
    assert payload["effective_tier"] == "trial"
    assert payload["entitlements"]["venruk_ai"] is True
    assert payload["entitlements"]["execution"] is True


def test_post_trial_free_entitlements(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_ACCOUNT_STORE", str(tmp_path))
    store = AccountStateStore()
    record = store.load("dev@example.com", "default")
    record.trial_ends_at = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    store.save(record)
    record = store.touch_feature("dev@example.com", "default", "execution")
    payload = resolve_effective_entitlements(record)
    assert payload["trial_active"] is False
    assert payload["entitlements"]["execution"] is False
    assert any(g["feature"] == "execution" for g in payload["ghost_features"])


def test_touch_feature_records_usage(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_ACCOUNT_STORE", str(tmp_path))
    store = AccountStateStore()
    record = store.touch_feature("dev@example.com", "default", "knowledge_publishing")
    assert "knowledge_publishing" in record.feature_usage


def test_expired_trial_record_manual() -> None:
    record = AccountRecord(
        subject="x@y.com",
        tenant_id="default",
        billing_tier="free",
        trial_started_at="2026-01-01T00:00:00+00:00",
        trial_ends_at="2026-01-10T00:00:00+00:00",
    )
    assert is_trial_active(record, now=datetime(2026, 2, 1, tzinfo=UTC)) is False
