"""EKPP Phase K3 gate — reports, PC-02 narrative reuse, routes, CLI."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.product.delight.guardrails import GuardrailRejection
from venruk.product.knowledge import (
    ENGINEERING_REPORT_VERSION,
    REPORT_KINDS,
    ReportGenerators,
    get_knowledge_service,
    reset_knowledge_service,
)
from venruk.product.knowledge.reports import PC02_EXECUTIVE_SUMMARY, PC02_NARRATIVE_REF
from venruk.product.voice.llm_formatter import FormattedNarrative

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
    (root / "api.py").write_text("def handler():\n    return {}\n")
    from venruk.dashboard.routes.workspace_routes import build_workspace_route_services

    ws = build_workspace_route_services(root).workspace_service.build(
        root, persist=False, notify_runtime=False
    )
    return root, ws


def test_report_kinds_defined() -> None:
    assert "cto" in REPORT_KINDS
    assert "executive" in REPORT_KINDS
    assert "technical_debt" in REPORT_KINDS


def test_cto_report_uses_pc02_executive_summary(tmp_path: Path, monkeypatch) -> None:
    root, ws = _fixture_workspace(tmp_path)
    calls: list[str] = []

    def _fake_summary(*_args, **_kwargs):
        calls.append(PC02_EXECUTIVE_SUMMARY)
        return FormattedNarrative(
            text="CTO summary from PC-02.",
            tone="professional",
            facts=("Grade: A",),
            confidence=1.0,
        )

    monkeypatch.setattr(
        "venruk.product.knowledge.reports.get_narrative_engine",
        lambda **_: type("E", (), {"executive_summary": _fake_summary})(),
    )

    service = get_knowledge_service(project_root=root)
    report = service.generate_report(ws, "cto")

    assert calls == [PC02_EXECUTIVE_SUMMARY]
    assert PC02_NARRATIVE_REF in report.narrative_refs
    assert PC02_EXECUTIVE_SUMMARY in report.narrative_refs
    narrative_sections = [s for s in report.sections if s.get("id") == "executive_narrative"]
    assert len(narrative_sections) == 1
    assert narrative_sections[0]["source"] == PC02_NARRATIVE_REF


def test_executive_report_uses_pc02_narrative(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    report = service.generate_report(ws, "executive")
    assert PC02_NARRATIVE_REF in report.narrative_refs
    assert report.audience == "executive"


def test_guardrail_fallback_uses_deterministic_table(tmp_path: Path, monkeypatch) -> None:
    root, ws = _fixture_workspace(tmp_path)
    from venruk.product.delight.guardrails import GuardrailStage

    from venruk.app.core_coordinator import get_platform_core_coordinator

    intel = get_platform_core_coordinator().derive_intelligence(ws, project_root=root)
    objects = get_knowledge_service(project_root=root).generate_objects(ws, record_session=False)

    def _reject(*_a, **_k):
        raise GuardrailRejection(GuardrailStage.CONFIDENCE, "blocked for test")

    monkeypatch.setattr(
        "venruk.product.knowledge.reports.get_narrative_engine",
        lambda **_: type("E", (), {"executive_summary": lambda *a, **k: (_reject())})(),
    )

    report = ReportGenerators(project_root=root).generate("cto", ws, intel, objects)
    narrative = report.sections[0]
    assert narrative.get("guardrail_fallback") is True
    assert narrative.get("source") == "deterministic_fallback"
    assert "guardrail_fallback" in report.narrative_refs


def test_engineering_and_technical_debt_reports(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    eng = service.generate_report(ws, "engineering")
    debt = service.generate_report(ws, "technical_debt")
    assert eng.kind == "engineering"
    assert debt.kind == "technical_debt"
    assert len(eng.sections) >= 3
    assert any(s["id"] == "debt" for s in debt.sections)


def test_report_published_event(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    report = service.generate_report(ws, "cto")
    events = service.repository.events_path.read_text()
    assert "knowledge.report.published" in events
    assert report.report_id in events


def test_v1_report_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root, _ = _fixture_workspace(tmp_path)
    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    created = client.post(
        "/v1/api/product/knowledge/reports",
        json={"kind": "cto"},
    )
    assert created.status_code == 200
    body = created.json()
    assert body["schema"] == ENGINEERING_REPORT_VERSION
    rid = body["report"]["report_id"]

    fetched = client.get(f"/v1/api/product/knowledge/reports/{rid}")
    assert fetched.status_code == 200
    assert fetched.json()["manifest"]["artifact_kind"] == "report"

    bad = client.post("/v1/api/product/knowledge/reports", json={"kind": "alien"})
    assert bad.status_code == 400
