"""FND3 — auth scopes, rate limits, audit trail, compliance export, fail-open CI."""
from __future__ import annotations

import asyncio

import pytest
from fastapi.testclient import TestClient

from venruk.compliance.export import build_compliance_export, validate_compliance_export
from venruk.contracts.scan_report.v1 import ReportProfile, ScanReport
from venruk.integrations.ci_gateway import CIGateway, GateResult
from venruk.platform.problem_details import rate_limit_problem
from venruk.platform.rate_limit import TenantRateLimiter, normalize_route, parse_rate_limit
from venruk.trust.audit import workspace_audit_emitter
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope, has_scope, scopes_for_roles
from venruk.workspace import create_workspace


def test_scope_role_mapping() -> None:
    admin = IdentityContext(subject_id="a1", roles=("admin",))
    viewer = IdentityContext(subject_id="v1", roles=("viewer",))
    assert has_scope(admin, Scope.ORG_ADMIN)
    assert has_scope(viewer, Scope.REPO_READ)
    assert not has_scope(viewer, Scope.REPO_WRITE)
    assert Scope.COMPLIANCE_READ in scopes_for_roles(("compliance",))


def test_rate_limit_spec_parsing() -> None:
    parsed = parse_rate_limit("100/minute")
    assert parsed.max_requests == 100
    assert parsed.window_seconds == 60


def test_rate_limiter_blocks_after_threshold() -> None:
    limiter = TenantRateLimiter()
    route = normalize_route("GET", "/api/workspace/view/engineering")
    first = limiter.check("tenant-a", route)
    assert first is not None and first.allowed
    for _ in range(99):
        limiter.check("tenant-a", route)
    blocked = limiter.check("tenant-a", route)
    assert blocked is not None
    assert not blocked.allowed
    assert blocked.remaining == 0


def test_rate_limit_problem_details_shape() -> None:
    problem = rate_limit_problem(limit=100, retry_after=42, instance="/api/workspace/view/engineering")
    payload = problem.to_dict()
    assert payload["status"] == 429
    assert payload["type"].endswith("/rate-limit-exceeded")
    assert payload["retry_after"] == 42


def test_workspace_access_is_audited(tmp_path) -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from venruk.dashboard.enterprise import install_enterprise_layer

    root = tmp_path / "repo"
    root.mkdir()
    app = FastAPI()

    @app.get("/api/workspace/view/{kind}")
    def view(kind: str) -> dict[str, str]:
        return {"status": "ok", "kind": kind}

    install_enterprise_layer(app, project_root=root, rate_limiter=TenantRateLimiter())
    client = TestClient(app)
    response = client.get("/api/workspace/view/engineering")
    assert response.status_code == 200

    log_path = root / ".venruk" / "store" / "workspace_access_audit.jsonl"
    assert log_path.exists()
    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert lines
    assert "workspace.view.accessed" in lines[-1]


def test_compliance_export_validates_schema(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("password = 'secret'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    report = ScanReport(
        schema_version="scan_report/1.0",
        profile=ReportProfile.COMPLIANCE,
        snapshot_id="snap-1",
        scan_id=ws.scan_id,
        repo_id=ws.repo_id,
        tenant_id="default",
        summary={"finding_count": len(ws.findings)},
        findings_summary={"total": len(ws.findings)},
        intelligence={},
        provenance={},
        content_hash=ws.content_hash,
    )
    payload = build_compliance_export(
        report,
        findings=list(ws.findings),
        workspace=ws.to_dict(),
    )
    ok, errors = validate_compliance_export(payload)
    assert ok, errors
    assert payload["compliance_extras"]["content_hash"].startswith("sha256:")


@pytest.mark.asyncio
async def test_ci_gateway_fail_open_on_timeout() -> None:
    async def slow_fetcher(repo_id: str, profile: str) -> GateResult:
        await asyncio.sleep(2)
        return GateResult(passed=False, reason="blocked", exit_code=1, blocking_findings=3)

    gateway = CIGateway(fetcher=slow_fetcher, timeout_s=0.01)
    result = await gateway.evaluate_gate("repo-1", "security")
    assert result.passed is True
    assert result.bypassed is True
    assert result.exit_code == 0


def test_ci_gateway_fail_closed_when_reachable() -> None:
    async def blocking_fetcher(repo_id: str, profile: str) -> GateResult:
        return GateResult(passed=False, reason="blocker findings", exit_code=1, blocking_findings=2)

    gateway = CIGateway(fetcher=blocking_fetcher, timeout_s=5.0)
    result = gateway.evaluate_gate_sync("repo-1", "security")
    assert result.passed is False
    assert result.exit_code == 1
    assert result.blocking_findings == 2


def test_audit_emitter_writes_append_only(tmp_path) -> None:
    emitter = workspace_audit_emitter(tmp_path)
    emitter.workspace_accessed(
        actor="user-1",
        tenant_id="tenant-a",
        repo_id="repo-a",
        view_kind="engineering",
        ip_address="127.0.0.1",
    )
    emitter.workspace_accessed(
        actor="user-1",
        tenant_id="tenant-a",
        repo_id="repo-a",
        view_kind="security",
        ip_address="127.0.0.1",
    )
    log_path = tmp_path / ".venruk" / "store" / "workspace_access_audit.jsonl"
    lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert "sha256:" in lines[0]
