"""P-06 Wave 3 — copilot kernel tier gate (H-11)."""

from __future__ import annotations

from datetime import UTC, datetime

from venruk.copilot.config import CopilotConfig
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.models import CopilotScope
from venruk.platform.account_state import AccountStateStore


def test_copilot_kernel_blocks_free_tier_when_quota_exhausted(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_ACCOUNT_STORE", str(tmp_path / "accounts"))
    store = AccountStateStore()
    subject = "default"
    tenant_id = "default"
    record = store.load(subject, tenant_id)
    record.trial_ends_at = "2020-01-01T00:00:00+00:00"
    bucket = f"venruk_ai:{datetime.now(UTC).strftime('%Y-%m')}"
    record.meter_usage[bucket] = 1000
    store.save(record)

    kernel = CopilotKernel(CopilotConfig(billing_tier="pro"))
    response = kernel.ask(
        "What changed in auth?",
        scope=CopilotScope(organization_id=subject, tenant_id=tenant_id, project_root=str(tmp_path)),
    )
    assert "quota exceeded" in response.content.lower() or "not available" in response.content.lower()
