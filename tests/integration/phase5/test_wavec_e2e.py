"""E2E integration — Phase 5 Wave C (final)."""
from __future__ import annotations

import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from venruk.dashboard.copilot_panel import build_copilot_panel
from venruk.dashboard.server import app
from venruk.integrations.github_app import GitHubAppHandler
from venruk.integrations.mcp_server import invoke_tool
from venruk.integrations.runtime import get_runtime_bridge
from venruk.search import search_workspace
from venruk.workflow import RenderTarget, get_publish_registry
from venruk.workspace import create_workspace


@pytest.fixture
def small_repo(tmp_path: Path) -> Path:
    root = tmp_path / "small"
    root.mkdir()
    (root / "app.py").write_text("password = 'x'\n")
    (root / "pyproject.toml").write_text('[project]\nname = "small"\nversion = "0.1.0"\n')
    return root


@pytest.fixture
def monorepo(tmp_path: Path) -> Path:
    root = tmp_path / "mono"
    for pkg in ("core", "api", "web"):
        d = root / "packages" / pkg
        d.mkdir(parents=True)
        (d / "main.py").write_text(f"# {pkg}\n")
    (root / "pyproject.toml").write_text('[project]\nname = "mono"\nversion = "0.1.0"\n')
    return root


def test_e2e_copilot_panel_from_workspace(small_repo: Path) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    panel = build_copilot_panel(ws)
    assert panel["panel"] == "copilot"
    assert panel["widgets"]
    assert panel["content_hash"] == ws.content_hash


def test_e2e_search_api(small_repo: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PROJECT_ROOT", str(small_repo))
    client = TestClient(app)
    resp = client.get("/api/search", params={"q": "small", "project_root": str(small_repo)})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["indexed_count"] >= 1


def test_e2e_copilot_dashboard_endpoint(small_repo: Path) -> None:
    client = TestClient(app)
    resp = client.get("/api/workspace/copilot", params={"project_root": str(small_repo)})
    assert resp.status_code == 200
    assert resp.json()["copilot"]["panel"] == "copilot"


def test_e2e_runtime_webhook(small_repo: Path) -> None:
    client = TestClient(app)
    resp = client.post(
        "/api/runtime/webhook/ci",
        json={"id": "evt-1", "message": "deploy ok", "workspace_id": "ws-1"},
        params={"project_root": str(small_repo)},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"


def test_e2e_mcp_search_tool(small_repo: Path) -> None:
    result = invoke_tool("venruk_search", {"project_root": str(small_repo), "query": "small"})
    assert result["indexed_count"] >= 1


def test_e2e_github_app_handler(small_repo: Path) -> None:
    handler = GitHubAppHandler(small_repo)
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    assert ws.review
    e2e = handler.publish_review_e2e(
        ws.review,
        owner="org",
        repo="repo",
        pr_number=1,
        head_sha="deadbeef",
        token=None,
    )
    assert e2e["review_id"] == ws.review.review_id
    assert e2e["merge_status"]["review_id"] == ws.review.review_id


def test_e2e_publish_registry_all_targets(small_repo: Path) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    assert ws.review
    reg = get_publish_registry()
    for target, kwargs in [
        (RenderTarget.GITHUB_PR, {"owner": "o", "repo": "r", "pr_number": 1}),
        (RenderTarget.GITHUB_CHECK, {"owner": "o", "repo": "r", "head_sha": "abc"}),
        (RenderTarget.GITLAB_MR, {"project_id": "1", "mr_iid": 2}),
        (RenderTarget.AZURE_DEVOPS, {"organization": "o", "project": "p", "repository_id": "r", "pull_request_id": 1}),
        (RenderTarget.BITBUCKET, {"workspace": "w", "repo_slug": "r", "pull_request_id": 1}),
    ]:
        result = reg.publish(ws.review, target, **kwargs)
        assert result.target


def test_e2e_monorepo_workspace(monorepo: Path) -> None:
    start = time.perf_counter()
    ws = create_workspace(monorepo, persist=False, notify_runtime=False)
    assert time.perf_counter() - start < 45.0
    assert ws.repo_id == "mono"
    hits = search_workspace("mono", workspace=ws)
    assert hits["indexed_count"] >= 1


def test_e2e_runtime_bridge_datadog() -> None:
    from venruk.integrations.runtime import get_runtime_bridge

    bridge = get_runtime_bridge()
    result = bridge.ingest_datadog({"id": "dd-e2e", "title": "latency", "priority": "p2"})
    assert result.get("context_update") is not None
