"""OLP Phase L5 gate — wisdom lessons, lifecycle, organization summary."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.intelligence.fleet_pattern_aggregator import reset_fleet_pattern_aggregator
from venruk.intelligence.services.bundle import derive_intelligence
from venruk.product.execution import reset_execution_service
from venruk.product.execution.learning import reset_learning_stub_registry
from venruk.product.learning import (
    DEFAULT_LESSON_CONFIDENCE_FLOOR,
    WISDOM_ENTRY_VERSION,
    OrganizationPattern,
    OutcomeRecord,
    WisdomEntry,
    WisdomService,
    get_learning_service,
    reset_learning_service,
    reset_outcome_runtime_registry,
)
from venruk.product.learning.patterns import PatternDiscoveryService
from venruk.learning.fabric import LearningFabric


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_learning_service()
    reset_outcome_runtime_registry()
    reset_learning_stub_registry()
    reset_execution_service()
    reset_fleet_pattern_aggregator()
    yield
    reset_learning_service()
    reset_outcome_runtime_registry()
    reset_learning_stub_registry()
    reset_execution_service()
    reset_fleet_pattern_aggregator()


def _lesson_outcomes(org: str, n: int = 3) -> list[OutcomeRecord]:
    return [
        OutcomeRecord.build(
            source="api",
            organization=org,
            issue_type="ci_lint",
            root_cause_ref="missing ruff directive in workflow",
            final_outcome="improvement",
            confidence_predicted=0.9,
            validation_results={"confidence_actual": 0.95},
            outcome_id=f"out.wisdom.{i}",
        )
        for i in range(n)
    ]


def test_wisdom_entry_roundtrip() -> None:
    entry = WisdomEntry.build(
        statement="Prefer gradual migrations for CI lint fixes",
        category="ci_practice",
        supporting_outcomes_n=4,
        evidence_refs=("out.1", "out.2"),
        confidence=0.82,
        org_scope="org-l5",
        pattern_id="pat.ci.1",
    )
    restored = WisdomEntry.from_dict(entry.to_dict())
    assert restored.lesson_id == entry.lesson_id
    assert restored.confidence == pytest.approx(0.82, abs=0.01)
    assert restored.schema_version == WISDOM_ENTRY_VERSION


def test_wisdom_distills_from_confirmed_patterns(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    service = get_learning_service(project_root=tmp_path)
    for record in _lesson_outcomes("org-l5", 4):
        service.ingest_outcome(record)

    summary = service.run_learning(organization="org-l5")
    assert summary.lessons_new >= 1

    lessons = service.list_wisdom(organization="org-l5", status="active")
    assert len(lessons) >= 1
    lesson = lessons[0]
    assert lesson.confidence >= DEFAULT_LESSON_CONFIDENCE_FLOOR
    assert lesson.supporting_outcomes_n >= 3
    assert "learning.lesson.recorded" in service.repository.events_path.read_text()


def test_wisdom_skips_when_flag_disabled(tmp_path: Path) -> None:
    service = get_learning_service(project_root=tmp_path)
    for record in _lesson_outcomes("org-l5", 4):
        service.ingest_outcome(record)

    summary = service.run_learning(organization="org-l5")
    assert summary.lessons_new == 0
    assert service.list_wisdom(organization="org-l5", status="active") == []


def test_wisdom_retires_on_contradictory_evidence(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    service = get_learning_service(project_root=tmp_path)
    for record in _lesson_outcomes("org-l5", 4):
        service.ingest_outcome(record)
    service.run_learning(organization="org-l5")
    active_before = service.list_wisdom(organization="org-l5", status="active")
    assert active_before

    for i in range(5):
        service.ingest_outcome(
            OutcomeRecord.build(
                source="api",
                organization="org-l5",
                issue_type="ci_lint",
                root_cause_ref="missing ruff directive in workflow",
                final_outcome="regression",
                outcome_id=f"out.wisdom.reg.{i}",
            )
        )

    summary = service.run_learning(organization="org-l5", window_days=1)
    assert summary.lessons_retired >= 1
    events = service.repository.events_path.read_text()
    assert '"status": "retired"' in events or "retired" in events


def test_organization_payload_includes_wisdom(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    service = get_learning_service(project_root=tmp_path)
    for record in _lesson_outcomes("org-l5", 4):
        service.ingest_outcome(record)
    service.run_learning(organization="org-l5")

    payload = service.organization_report(organization="org-l5")
    assert payload["organization"] == "org-l5"
    assert len(payload["most_common_problems"]) >= 1
    assert len(payload["engineering_wisdom"]) >= 1
    assert payload["wisdom_summary"]["active"] >= 1


def test_intelligence_bundle_enriched_with_wisdom(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    root = tmp_path / "proj"
    root.mkdir()
    (root / "lib.py").write_text("x = 1\n")
    from venruk.dashboard.routes.workspace_routes import build_workspace_route_services

    service = get_learning_service(project_root=root)
    for record in _lesson_outcomes("default", 4):
        service.ingest_outcome(record)
    service.run_learning(organization="default")

    ws = build_workspace_route_services(root).workspace_service.build(
        root, persist=False, notify_runtime=False
    )
    bundle = derive_intelligence(ws, project_root=root)
    assert bundle.organization_wisdom is not None
    assert len(bundle.organization_wisdom) >= 1
    payload = bundle.to_dict()
    assert "organization_wisdom" in payload


def test_v1_wisdom_and_organization_routes(tmp_path: Path, monkeypatch) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    service = get_learning_service(project_root=tmp_path)
    for record in _lesson_outcomes("org-l5", 4):
        service.ingest_outcome(record)
    service.run_learning(organization="org-l5")

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    wisdom_resp = client.get(
        "/v1/api/product/learning/wisdom",
        params={"organization": "org-l5"},
    )
    assert wisdom_resp.status_code == 200
    wisdom_body = wisdom_resp.json()
    assert wisdom_body["schema"] == WISDOM_ENTRY_VERSION
    assert wisdom_body["wisdom"]["summary"]["active"] >= 1

    org_resp = client.get(
        "/v1/api/product/learning/organization",
        params={"organization": "org-l5"},
    )
    assert org_resp.status_code == 200
    org_body = org_resp.json()
    assert len(org_body["organization"]["engineering_wisdom"]) >= 1


def test_wisdom_service_unit_retire_stale_pattern() -> None:
    fabric = LearningFabric()
    svc = PatternDiscoveryService(fabric, support_threshold=3)
    outcomes = _lesson_outcomes("org-l5", 3)
    patterns = svc.discover("org-l5", outcomes)
    assert patterns

    from venruk.product.learning.store import LearningRepository
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        store = LearningRepository(root)
        wisdom = WisdomService(root, store=store)
        result = wisdom.distill(patterns, outcomes, organization="org-l5")
        assert result.new_n == 0  # flag off

        import os

        os.environ["VENRUK_PRODUCT_LEARNING_WISDOM"] = "true"
        result_on = wisdom.distill(patterns, outcomes, organization="org-l5")
        assert result_on.new_n >= 1

        stale_patterns = [
            OrganizationPattern.build(
                kind="ci_failure",
                statement="Other issue",
                support_outcome_ids=("out.other.1",),
                first_seen=outcomes[0].recorded_at,
                last_seen=outcomes[-1].recorded_at,
                organization="org-l5",
                pattern_id="pat.stale",
            )
        ]
        retired = wisdom.distill(stale_patterns, outcomes, organization="org-l5")
        assert retired.retired_n >= 1
