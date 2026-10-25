"""Sprint 9 Phase 9.4 — PC-03 AI Fix Agent product facade + mandatory governance gate."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.app.core_coordinator import reset_platform_core_coordinator
from venruk.engineering_os.coordinator import reset_engineering_os_coordinator
from venruk.app.job_orchestrator import reset_job_orchestrator
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.event_spine import reset_event_spine_router
from venruk.product.fix_agent import get_fix_agent_service, reset_fix_agent_service
from venruk.product.registry import get_product_registry, reset_product_registry
from venruk.reasoning.coordinator import reset_reasoning_coordinator
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset() -> None:
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_event_spine_router, reset_job_orchestrator,
        reset_engineering_os_coordinator, reset_product_registry, reset_fix_agent_service,
    ):
        r()
    yield
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_event_spine_router, reset_job_orchestrator,
        reset_engineering_os_coordinator, reset_product_registry, reset_fix_agent_service,
    ):
        r()


def _workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("import os\neval(os.environ['X'])\n")
    return create_workspace(root, persist=False, notify_runtime=False), root


def test_pc03_registered_partial() -> None:
    rec = get_product_registry().get("PC-03")
    assert rec.status == "partial"
    assert rec.package == "venruk.product.fix_agent"


def test_pc03_plan_is_reasoning_grounded_and_requires_approval(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    plan = get_fix_agent_service(project_root=root).plan(ws, "finding-1")
    assert plan.requires_human_approval is True
    assert plan.reasoning_trace_id.startswith("rtrace-")
    assert plan.evidence


def test_pc03_apply_rejected_for_unknown_remediation(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    result = get_fix_agent_service(project_root=root).apply(ws, "rem-nonexistent", actor="dev")
    # governance may pass, but unknown remediation must never apply
    assert result.status in {"failed", "forbidden"}
    assert result.status != "applied"


def test_pc03_apply_blocks_unapproved_remediation(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    svc = get_fix_agent_service(project_root=root)

    # Seed a remediation in awaiting_approval (not approved).
    from venruk.fixes.autonomous import AutonomousRemediationEngine, RemediationRecord, RemediationStore

    store = RemediationStore(root)
    store.save(
        RemediationRecord(
            remediation_id="rem-await", finding_id="f1", state="awaiting_approval",
            attempts=1, fix_code="x", explanation="e", evidence_refs=["f1"], confidence="medium",
            requires_human_review=True, approved_by="", rejected_by="", reject_reason="",
            pr_url="", created_at="t", updated_at="t", transitions=[],
        )
    )
    result = svc.apply(ws, "rem-await", actor="dev")
    # Must never apply without explicit human approval (spec §Human Approval).
    assert result.status in {"awaiting_approval", "forbidden"}
    assert result.status != "applied"


def test_pc03_apply_forbidden_when_governance_blocks(tmp_path: Path, monkeypatch) -> None:
    ws, root = _workspace(tmp_path)
    svc = get_fix_agent_service(project_root=root)

    from venruk.reasoning.governance import GovernanceVerdict, ReasoningGovernance

    monkeypatch.setattr(
        ReasoningGovernance,
        "evaluate",
        lambda self, workspace: GovernanceVerdict(passed=False, notes=("blocked by policy",), blocked_count=1),
    )
    result = svc.apply(ws, "rem-any", actor="dev")
    assert result.status == "forbidden"
    assert result.governance_passed is False


def test_pc03_generate_produces_awaiting_approval(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    svc = get_fix_agent_service(project_root=root)

    class _Finding:
        id = "f-gen"
        title = "Hardcoded secret"
        severity = "high"
        effort_band = "small"
        confidence = "high"
        file_path = "app.py"

    record = svc.generate(_Finding())
    assert record["state"] in {"awaiting_approval", "failed", "max_attempts_exceeded"}
    # never auto-applied
    assert record["state"] != "approved"


def test_pc03_approve_then_apply_flow(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    svc = get_fix_agent_service(project_root=root)

    class _Finding:
        id = "f-flow"
        title = "SQL injection"
        severity = "critical"
        effort_band = "small"
        confidence = "high"
        file_path = "app.py"

    record = svc.generate(_Finding())
    if record["state"] != "awaiting_approval":
        pytest.skip("finding not eligible in this fixture")
    rid = record["remediation_id"]
    approved = svc.approve(rid, actor="lead")
    assert approved["state"] == "approved"
    result = svc.apply(ws, rid, actor="lead")
    # governance passes (no blocked recs) → applied via audited command bus
    assert result.status in {"applied", "failed"}
    assert result.governance_passed is True


def test_v1_fix_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("eval(input())\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    recommend = client.get("/v1/api/product/fix/recommend", params={"finding_id": "f1"})
    assert recommend.status_code == 200
    assert recommend.json()["plan"]["requires_human_approval"] is True

    apply_resp = client.post("/v1/api/product/fix/apply", json={"remediation_id": "rem-x", "actor": "dev"})
    assert apply_resp.status_code == 200
    assert apply_resp.json()["apply_result"]["status"] != "applied"

    generate = client.post("/v1/api/product/fix/generate", json={"finding_id": "f1"})
    assert generate.status_code in {200, 404}

    approve = client.post(
        "/v1/api/product/fix/approve",
        json={"remediation_id": "rem-x", "actor": "dev"},
    )
    assert approve.status_code == 200

    reject = client.post(
        "/v1/api/product/fix/reject",
        json={"remediation_id": "rem-x", "actor": "dev", "reason": "defer"},
    )
    assert reject.status_code == 200
