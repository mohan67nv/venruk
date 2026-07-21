"""P-06 Wave 3 — entitlements enforcement matrix (H-12)."""

from __future__ import annotations

from venruk.platform.entitlements import (
    EntitlementError,
    ai_ask_monthly_limit,
    assert_ai_ask_allowed,
    assert_feature_allowed,
    enforcement_matrix,
    feature_allowed,
)


def test_enforcement_matrix_documents_metered_jobs() -> None:
    matrix = enforcement_matrix()
    assert "venruk_ai" in matrix
    assert matrix["metered_jobs"]["fleet.scan"] == "execution"
    assert matrix["venruk_ai"]["pro"] is True
    assert matrix["venruk_ai"]["free"] is False


def test_feature_allowed_respects_manifest() -> None:
    assert feature_allowed("free", "execution") is False
    assert feature_allowed("pro", "execution") is True
    assert feature_allowed("enterprise", "graph_intel") is True


def test_ai_ask_quota_blocks_when_exhausted() -> None:
    limit = ai_ask_monthly_limit("pro")
    try:
        assert_ai_ask_allowed("pro", monthly_usage=limit)
        raise AssertionError("expected EntitlementError")
    except EntitlementError as exc:
        assert exc.feature == "ai_ask_monthly"


def test_assert_feature_allowed_raises_for_execution_on_free() -> None:
    try:
        assert_feature_allowed("free", "execution")
        raise AssertionError("expected EntitlementError")
    except EntitlementError as exc:
        assert exc.feature == "execution"
