"""P-06 Wave 2 — suppressions store tests (H-06)."""

from __future__ import annotations

from venruk.governance.suppressions import SuppressionStore


def test_suppression_store_org_isolation(tmp_path) -> None:
    store = SuppressionStore(tmp_path)
    created = store.create(
        org_id="org-a",
        repo_id="repo-1",
        rule_id="CC-SEC-001",
        reason="Accepted risk for legacy module",
        created_by="owner@org-a",
    )
    assert store.get(created.suppression_id, "org-a") is not None
    assert store.get(created.suppression_id, "org-b") is None

    listed_a = store.list_for_org("org-a", repo_id="repo-1")
    listed_b = store.list_for_org("org-b")
    assert len(listed_a) == 1
    assert listed_b == []

    deactivated = store.deactivate(created.suppression_id, "org-a")
    assert deactivated is not None
    assert deactivated.active is False
    assert store.list_for_org("org-a", repo_id="repo-1") == []
