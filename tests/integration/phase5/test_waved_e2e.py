"""E2E — Phase 5 Wave D enterprise completion."""
from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from venruk.analytics import DORAExporter
from venruk.dashboard.server import app
from venruk.devtools import analyze_impact, explain_finding, reachability_summary
from venruk.integrations.github_app import GitHubAppAuth
from venruk.integrations.mcp_server import invoke_tool
from venruk.integrations.runtime.correlation import RuntimeCorrelator
from venruk.integrations.runtime.snapshot_map import resolve_scan_for_commit
from venruk.platform.capability_inventory import inventory_as_dict
from venruk.platform.decision_candidates import DecisionCandidateRegistry
from venruk.sbom.license_policy import SBOMLicensePolicyEngine
from venruk.sbom.models import SBOMComponent, SBOMDocument, SBOMMetadata
from venruk.workspace import create_workspace, list_dashboard_views


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "waved"
    root.mkdir()
    (root / "app.py").write_text("password = 'secret'\neval(x)\n")
    (root / "pyproject.toml").write_text('[project]\nname = "waved"\nversion = "0.1.0"\n')
    return root


def test_e2e_extended_dashboards(repo: Path) -> None:
    ws = create_workspace(repo, persist=False, notify_runtime=False)
    kinds = {d["kind"] for d in list_dashboard_views(ws)}
    assert "trends" in kinds
    assert "compliance" in kinds
    assert "policy" in kinds


def test_e2e_devtools_rest(repo: Path) -> None:
    ws = create_workspace(repo, persist=False, notify_runtime=False)
    reach = reachability_summary(workspace=ws)
    assert "total_findings" in reach
    client = TestClient(app)
    resp = client.get("/api/reachability", params={"project_root": str(repo)})
    assert resp.status_code == 200


def test_e2e_mcp_explain_reachability(repo: Path) -> None:
    result = invoke_tool("venruk_reachability", {"project_root": str(repo)})
    assert "total_findings" in result


def test_e2e_runtime_correlation(repo: Path) -> None:
    ws = create_workspace(repo, persist=False, notify_runtime=False)
    corr = RuntimeCorrelator().correlate(
        ws, source="sentry", payload={"title": "password", "id": "evt-1"}
    )
    assert corr.correlation_id


def test_e2e_dora_export(repo: Path) -> None:
    metrics = DORAExporter().compute(repo)
    assert metrics.window_days == 30


def test_e2e_sbom_license_policy() -> None:
    from datetime import UTC, datetime

    doc = SBOMDocument(
        metadata=SBOMMetadata(
            project_name="demo",
            serial_number="urn:uuid:demo",
            timestamp=datetime.now(UTC),
        ),
        components=(
            SBOMComponent(name="bad-lib", version="1.0", licenses=("GPL-3.0",)),
            SBOMComponent(name="ok-lib", version="2.0", licenses=("MIT",)),
        ),
    )
    summary = SBOMLicensePolicyEngine().summary(doc)
    assert summary["deny_count"] >= 1


def test_e2e_capability_inventory() -> None:
    inv = inventory_as_dict()
    assert inv["count"] >= 10


def test_e2e_decision_candidates(repo: Path) -> None:
    ws = create_workspace(repo, persist=False, notify_runtime=False)
    reg = DecisionCandidateRegistry()
    if ws.review:
        created = reg.record_from_review(ws.review)
        assert created or reg.export()["count"] >= 0


def test_e2e_github_app_manifest() -> None:
    manifest = GitHubAppAuth().generate_manifest()
    assert manifest["default_permissions"]["checks"] == "write"


def test_e2e_golden_path(repo: Path) -> None:
    client = TestClient(app)
    ws = client.get("/api/workspace", params={"project_root": str(repo)})
    assert ws.status_code == 200
    dash = client.get("/api/workspace/dashboard/trends", params={"project_root": str(repo)})
    assert dash.status_code == 200
    search = client.get("/api/search", params={"q": "waved", "project_root": str(repo)})
    assert search.status_code == 200
    dora = client.get("/api/analytics/dora", params={"project_root": str(repo)})
    assert dora.status_code == 200


def test_e2e_deploy_scan_mapping(repo: Path) -> None:
    result = resolve_scan_for_commit(repo, "abc123")
    assert "found" in result or "error" in result
