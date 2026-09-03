"""EKPP Phase K5 gate — publishing runtime, ENG-0406 export, manifests."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.product.knowledge import (
    ENG0406_MODULE,
    PUBLICATION_MANIFEST_VERSION,
    get_knowledge_service,
    reset_knowledge_service,
)
from venruk.product.knowledge.export import ExportPipeline, artifact_to_scan_report
from venruk.product.knowledge.publishing import PublishingRuntime

if TYPE_CHECKING:
    pass


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_knowledge_service()
    yield
    reset_knowledge_service()


def _fixture_workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "main.py").write_text("print('hello')\n")
    from venruk.dashboard.routes.workspace_routes import build_workspace_route_services

    ws = build_workspace_route_services(root).workspace_service.build(
        root, persist=False, notify_runtime=False
    )
    return root, ws


def test_export_pipeline_uses_eng0406_scan_report_renderer(monkeypatch) -> None:
    calls: list[str] = []

    def _fake_generate(report, format="json", output_path=None, *, project_root=None):
        calls.append(format)
        if output_path is not None:
            output_path.write_text("# exported", encoding="utf-8")
        return "# exported"

    monkeypatch.setattr(
        "venruk.reports.scan_report_renderer.generate_from_scan_report",
        _fake_generate,
    )
    report = artifact_to_scan_report(
        artifact_kind="blueprint",
        artifact_id="bp.test",
        payload={"kind": "architecture", "title": "Arch", "sections": []},
        repo_id="acme",
        snapshot_id="snap-1",
    )
    pipeline = ExportPipeline()
    content = pipeline.export(report, "markdown")
    assert content == "# exported"
    assert calls == ["markdown"]


def test_export_module_declares_eng0406_binding() -> None:
    assert ENG0406_MODULE == "venruk.reports.scan_report_renderer"


def test_publish_blueprint_writes_markdown_and_html(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    bp = service.generate_blueprint(ws, "architecture")
    manifest = service.publish(
        artifact_kind="blueprint",
        artifact_id=bp.blueprint_id,
        workspace=ws,
        publisher="test",
    )

    assert "markdown" in manifest.exports
    assert "html" in manifest.exports
    md_path = root / manifest.exports["markdown"]
    html_path = root / manifest.exports["html"]
    assert md_path.exists()
    assert html_path.exists()
    assert "Venruk ScanReport" in md_path.read_text(encoding="utf-8")
    assert manifest.content_hash


def test_publish_cto_report_and_manifest_persisted(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    report = service.generate_report(ws, "cto")
    manifest = service.publish(
        artifact_kind="report",
        artifact_id=report.report_id,
        workspace=ws,
    )
    loaded = service.get_manifest(manifest.manifest_id)
    assert loaded is not None
    assert loaded.artifact_kind == "report"
    events = service.repository.events_path.read_text()
    assert "knowledge.publication.completed" in events


def test_external_targets_skipped_without_flag(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE_EXTERNAL_TARGETS", "false")
    runtime = PublishingRuntime(project_root=tmp_path)
    resolved = runtime.resolve_targets(("markdown", "slack", "html"))
    assert resolved == ("markdown", "html")
    assert "slack" not in resolved


def test_publish_aborts_when_all_targets_fail(tmp_path: Path, monkeypatch) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    bp = service.generate_blueprint(ws, "architecture")

    def _boom(*_a, **_k):
        raise RuntimeError("export failed")

    monkeypatch.setattr(
        "venruk.product.knowledge.export.ExportPipeline.export",
        _boom,
    )
    with pytest.raises(RuntimeError, match="all targets failed"):
        service.publish(
            artifact_kind="blueprint",
            artifact_id=bp.blueprint_id,
            targets=("markdown", "html"),
            workspace=ws,
        )


def test_v1_publish_route(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    bp = service.generate_blueprint(ws, "architecture")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    created = client.post(
        "/v1/api/product/knowledge/publish",
        json={
            "artifact_kind": "blueprint",
            "artifact_id": bp.blueprint_id,
            "targets": ["markdown", "html"],
        },
    )
    assert created.status_code == 200
    body = created.json()
    assert body["schema"] == PUBLICATION_MANIFEST_VERSION
    mid = body["manifest"]["manifest_id"]

    fetched = client.get(f"/v1/api/product/knowledge/manifests/{mid}")
    assert fetched.status_code == 200

    bad = client.post(
        "/v1/api/product/knowledge/publish",
        json={"artifact_kind": "blueprint"},
    )
    assert bad.status_code == 400
