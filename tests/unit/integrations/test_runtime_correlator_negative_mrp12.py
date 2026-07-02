"""MRP-12 / IR S9 — RuntimeCorrelator negative-path coverage."""
from __future__ import annotations

from datetime import UTC, datetime

from venruk.integrations.runtime.correlation import RuntimeCorrelator
from venruk.platform import PlatformConfidence, PlatformLifecycle, PlatformProvenance, PlatformScope, PlatformVersion, generate_id
from venruk.workspace.models import (
    CopilotContextSnapshot,
    EngineeringWorkspace,
    HealthSnapshot,
    RepositorySummary,
    RuntimeStatus,
)


def _empty_workspace() -> EngineeringWorkspace:
    return EngineeringWorkspace(
        workspace_id="ws-empty",
        repo_id="demo",
        scan_id="scan1",
        snapshot_id="snap1",
        review=None,
        findings=(),
        policy_results=(),
        recommendations=(),
        repository_summary=RepositorySummary(
            repo_id="demo",
            scan_id="scan1",
            finding_count=0,
            critical_count=0,
            high_count=0,
            grade="A",
            overall_score=100.0,
        ),
        health=HealthSnapshot(
            status="ok",
            risk_classification="low",
            blocked_recommendations=0,
            approval_required=0,
        ),
        portfolio=None,
        fleet=None,
        learning=None,
        copilot_context=CopilotContextSnapshot(
            scan_id="scan1",
            citation_count=0,
            has_review=False,
            review_id=None,
        ),
        runtime_status=RuntimeStatus(
            last_sync_at=datetime.now(UTC),
            cache_valid=True,
            pending_refresh=False,
            event_count=0,
        ),
        platform_version=PlatformVersion(platform_api_version="workspace/2.1", engine_version="workspace/2.1"),
        provenance=PlatformProvenance(engine_name="test", engine_version="1"),
        confidence=PlatformConfidence(score=0.8, source="test"),
        lifecycle=PlatformLifecycle(produced_at=datetime.now(UTC)),
        scope=PlatformScope.REPOSITORY,
        content_hash=generate_id("hash", "empty"),
    )


def test_runtime_correlator_empty_workspace_returns_no_hits() -> None:
    result = RuntimeCorrelator().correlate(
        _empty_workspace(),
        source="kubernetes",
        payload={"id": "evt-1", "message": "pod crash in payments-api"},
    )
    assert result.correlated_findings == ()
    assert len(result.correlated_findings) == 0
    assert result.event_id == "evt-1"
