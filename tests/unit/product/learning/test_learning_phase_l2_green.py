"""OLP Phase L2 gate — learning runs, pattern discovery, venruk learn."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.intelligence.fleet_pattern_aggregator import reset_fleet_pattern_aggregator
from venruk.learning.fabric import LearningFabric
from venruk.product.execution import reset_execution_service
from venruk.product.execution.learning import reset_learning_stub_registry
from venruk.product.learning import (
    DEFAULT_PATTERN_SUPPORT_THRESHOLD,
    LEARNING_RUN_SUMMARY_VERSION,
    ORGANIZATION_PATTERN_VERSION,
    LearningRuntime,
    OrganizationPattern,
    OutcomeRecord,
    get_learning_service,
    reset_learning_service,
    reset_outcome_runtime_registry,
)
from venruk.product.learning.patterns import PatternDiscoveryService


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


def _synthetic_outcomes(org: str, n: int = 3) -> list[OutcomeRecord]:
    records: list[OutcomeRecord] = []
    for i in range(n):
        records.append(
            OutcomeRecord.build(
                source="api",
                organization=org,
                issue_type="ci_lint",
                root_cause_ref="missing ruff directive in workflow",
                final_outcome="improvement",
                outcome_id=f"out.synthetic.{i}",
            )
        )
    return records


def test_pattern_discovery_confirms_at_support_threshold() -> None:
    fabric = LearningFabric()
    svc = PatternDiscoveryService(fabric, support_threshold=3)
    outcomes = _synthetic_outcomes("org-l2")
    svc.sync_outcomes_to_fabric(outcomes)
    patterns = svc.discover("org-l2", outcomes)
    assert len(patterns) >= 1
    pat = patterns[0]
    assert pat.kind == "ci_failure"
    assert len(pat.support_outcome_ids) >= DEFAULT_PATTERN_SUPPORT_THRESHOLD
    assert pat.confidence > 0


def test_learning_run_discovers_patterns_from_synthetic_stream(tmp_path: Path) -> None:
    service = get_learning_service(project_root=tmp_path)
    for record in _synthetic_outcomes("org-l2", 4):
        service.ingest_outcome(record)

    summary = service.run_learning(organization="org-l2", window_days=90)
    assert summary.status == "completed"
    assert summary.outcomes_processed >= 4
    assert summary.patterns_new >= 1

    patterns = service.list_patterns(organization="org-l2")
    assert len(patterns) >= 1
    events = service.repository.events_path.read_text()
    assert "learning.run.completed" in events
    assert "learning.pattern.discovered" in events


def test_learning_run_idempotent_by_run_id(tmp_path: Path) -> None:
    service = get_learning_service(project_root=tmp_path)
    for record in _synthetic_outcomes("org-l2", 3):
        service.ingest_outcome(record)

    first = service.run_learning(organization="org-l2")
    second = service.run_learning(organization="org-l2")
    assert first.run_id == second.run_id
    assert first.patterns_new == second.patterns_new


def test_learning_run_opens_execution_session(tmp_path: Path) -> None:
    from venruk.product.execution import get_execution_service

    service = get_learning_service(project_root=tmp_path)
    for record in _synthetic_outcomes("org-l2", 3):
        service.ingest_outcome(record)

    summary = service.run_learning(organization="org-l2")
    exec_service = get_execution_service(project_root=tmp_path)
    session = exec_service.get_session(summary.session_id)
    assert session is not None
    assert session.trigger == "learning_run"


def test_organization_pattern_roundtrip() -> None:
    pat = OrganizationPattern.build(
        kind="recurring_issue",
        statement="test pattern",
        support_outcome_ids=("out.1", "out.2", "out.3"),
        first_seen="2026-07-01T00:00:00+00:00",
        last_seen="2026-07-11T00:00:00+00:00",
    )
    restored = OrganizationPattern.from_dict(pat.to_dict())
    assert restored.pattern_id == pat.pattern_id
    assert restored.schema_version == ORGANIZATION_PATTERN_VERSION


def test_v1_learning_run_and_patterns_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    service = get_learning_service(project_root=tmp_path)
    for record in _synthetic_outcomes("org-l2", 3):
        service.ingest_outcome(record)

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    run_resp = client.post(
        "/v1/api/product/learning/run",
        json={"organization": "org-l2", "window_days": 90},
    )
    assert run_resp.status_code == 200
    assert run_resp.json()["schema"] == LEARNING_RUN_SUMMARY_VERSION

    pat_resp = client.get("/v1/api/product/learning/patterns", params={"organization": "org-l2"})
    assert pat_resp.status_code == 200
    assert pat_resp.json()["count"] >= 1

    summary_resp = client.get("/v1/api/product/learning/summary", params={"organization": "org-l2"})
    assert summary_resp.status_code == 200
    assert summary_resp.json()["summary"]["pattern_count"] >= 1


def test_fabric_receives_synced_outcomes(tmp_path: Path) -> None:
    fabric = LearningFabric()
    runtime = LearningRuntime(tmp_path, fabric=fabric)
    service = get_learning_service(project_root=tmp_path)
    for record in _synthetic_outcomes("org-l2", 3):
        service.ingest_outcome(record)

    runtime.run(organization="org-l2")
    outcomes = fabric.outcomes("org-l2")
    assert len(outcomes) >= 3
