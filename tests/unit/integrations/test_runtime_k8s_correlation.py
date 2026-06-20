"""MRP-07 / IR S6 — K8s workload correlation needles."""
from __future__ import annotations

from venruk.integrations.runtime.correlation import RuntimeCorrelator, _extract_needles
from venruk.workspace.models import EngineeringWorkspace, RepositorySummary, HealthSnapshot, CopilotContextSnapshot, RuntimeStatus
from venruk.platform import PlatformConfidence, PlatformLifecycle, PlatformProvenance, PlatformScope, PlatformVersion, generate_id


def _workspace_with_service_finding(service_name: str) -> EngineeringWorkspace:
    finding = {
        "id": "f1",
        "title": f"Vulnerability in {service_name} handler",
        "severity": "HIGH",
        "file_path": f"src/{service_name}/app.py",
        "description": service_name,
    }
    return EngineeringWorkspace(
        workspace_id="ws1",
        repo_id="demo",
        scan_id="scan1",
        snapshot_id="snap1",
        review=None,
        findings=(finding,),
        policy_results=(),
        recommendations=(),
        repository_summary=RepositorySummary(
            repo_id="demo",
            scan_id="scan1",
            finding_count=1,
            critical_count=0,
            high_count=1,
            grade="B",
            overall_score=80.0,
        ),
        health=HealthSnapshot(
            status="warn",
            risk_classification="medium",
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
            last_sync_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
            cache_valid=True,
            pending_refresh=False,
            event_count=0,
        ),
        platform_version=PlatformVersion(platform_api_version="workspace/2.1", engine_version="workspace/2.1"),
        provenance=PlatformProvenance(engine_name="test", engine_version="1"),
        confidence=PlatformConfidence(score=0.8, source="test"),
        lifecycle=PlatformLifecycle(produced_at=__import__("datetime").datetime.now(__import__("datetime").UTC)),
        scope=PlatformScope.REPOSITORY,
        content_hash=generate_id("ws", "demo"),
    )


def test_k8s_needles_include_deployment_name() -> None:
    payload = {
        "cluster": "prod",
        "deployments": [{"name": "payments-api", "containers": [{"image": "payments:1.2.3"}]}],
    }
    needles = _extract_needles("kubernetes_inventory", payload)
    assert "payments-api" in needles


def test_k8s_payload_matches_service_named_finding() -> None:
    ws = _workspace_with_service_finding("payments-api")
    payload = {"cluster": "prod", "workloads": [{"name": "payments-api"}]}
    result = RuntimeCorrelator().correlate(ws, source="kubernetes_inventory", payload=payload)
    assert len(result.correlated_findings) >= 1
    assert any("payments-api" in hit.match_reason for hit in result.correlated_findings)
