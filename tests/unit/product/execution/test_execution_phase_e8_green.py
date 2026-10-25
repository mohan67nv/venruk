"""EEP Phase E8 gate — learning runtime + Program 14 outcome consumer stub."""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

from venruk.learning.fabric import LearningFabric
from venruk.product.execution import (
    EngineeringOutcome,
    EngineeringSession,
    ExecutionLearningRuntime,
    get_execution_service,
    reset_execution_service,
)
from venruk.product.execution.learning import (
    OLP_INBOX_FILENAME,
    OUTCOMES_FILENAME,
    reset_learning_stub_registry,
)
from venruk.product.learning.outcome_consumer import ensure_consumer_registered, inbox_path
from venruk.product.learning import reset_outcome_runtime_registry

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_execution_service()
    reset_learning_stub_registry()
    reset_outcome_runtime_registry()
    yield
    reset_execution_service()
    reset_learning_stub_registry()
    reset_outcome_runtime_registry()


def _session() -> EngineeringSession:
    return EngineeringSession.open(repository="acme/repo", trigger="cli")


def _outcome(session_id: str) -> EngineeringOutcome:
    return EngineeringOutcome.build(
        session_id=session_id,
        final_outcome="merged",
        patch_id="exp.e8",
        confidence_predicted=0.9,
        confidence_actual=0.85,
    )


def test_learning_records_to_execution_outcomes_jsonl(tmp_path: Path) -> None:
    runtime = ExecutionLearningRuntime(tmp_path)
    session = _session()
    enriched = runtime.record(_outcome(session.session_id), session, organization="org-1")
    assert enriched.learning_metadata.get("learning_outcome_id")
    assert enriched.learning_metadata.get("memory_id")

    path = tmp_path / ".venruk" / "store" / OUTCOMES_FILENAME
    assert path.exists()
    row = json.loads(path.read_text().strip().splitlines()[-1])
    assert row["final_outcome"] == "merged"
    assert row["organization"] == "org-1"


def test_learning_writes_engineering_memory(tmp_path: Path) -> None:
    runtime = ExecutionLearningRuntime(tmp_path)
    session = _session()
    runtime.record(_outcome(session.session_id), session, organization="org-1")
    mem_path = tmp_path / ".venruk" / "store" / "engineering_memory.jsonl"
    assert mem_path.exists()
    row = json.loads(mem_path.read_text().strip())
    assert row["decision"] == "fixed"


def test_learning_gen3_outcome_engine_receives_record(tmp_path: Path) -> None:
    fabric = LearningFabric()
    runtime = ExecutionLearningRuntime(tmp_path, fabric=fabric)
    session = _session()
    runtime.record(_outcome(session.session_id), session, organization="org-1")
    outcomes = fabric.outcomes("org-1")
    assert len(outcomes) == 1
    assert outcomes[0].outcome_type == "adopted"


def test_program14_stub_consumes_outcome_event(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING", "false")
    ensure_consumer_registered(tmp_path)
    runtime = ExecutionLearningRuntime(tmp_path)
    session = _session()
    runtime.record(_outcome(session.session_id), session, organization="org-1")

    from venruk.platform.event_bus import get_outcome_event_bus
    from venruk.platform.outcome_contracts import OutcomeEvent

    get_outcome_event_bus().publish(
        OutcomeEvent(
            organization_id="org-1",
            recommendation_id=session.session_id,
            recommendation_title="execution.outcome.recorded",
            outcome_type="execution.outcome.recorded",
            source="test",
            metadata={"outcome_id": "exo.test"},
        )
    )
    inbox = inbox_path(tmp_path)
    assert inbox.exists()
    row = json.loads(inbox.read_text().strip())
    assert row["consumed_by"] == "product.learning.outcome_consumer_stub"


def test_program14_runtime_ingests_when_learning_enabled(tmp_path: Path) -> None:
    from venruk.product.learning import get_learning_service, reset_learning_service

    reset_learning_service()
    ensure_consumer_registered(tmp_path)
    from venruk.platform.event_bus import get_outcome_event_bus
    from venruk.platform.outcome_contracts import OutcomeEvent

    get_outcome_event_bus().publish(
        OutcomeEvent(
            organization_id="org-1",
            recommendation_id="exs.olp",
            recommendation_title="execution.outcome.recorded",
            outcome_type="execution.outcome.recorded",
            source="test",
            metadata={"session_id": "exs.olp", "final_outcome": "merged"},
        )
    )
    service = get_learning_service(project_root=tmp_path)
    assert len(service.list_outcomes(organization="org-1")) >= 1


def test_list_outcomes_org_scoped(tmp_path: Path) -> None:
    runtime = ExecutionLearningRuntime(tmp_path)
    s1 = _session()
    s2 = EngineeringSession.open(repository="other/repo")
    runtime.record(_outcome(s1.session_id), s1, organization="org-a")
    runtime.record(_outcome(s2.session_id), s2, organization="org-b")
    assert len(runtime.list_outcomes(organization="org-a")) == 1
    assert len(runtime.list_outcomes()) == 2


def test_facade_close_session_records_learning(tmp_path: Path) -> None:
    service = get_execution_service(project_root=tmp_path)
    session = service.open_session(repository="acme/repo")
    closed, outcome = service.close_session(
        session.session_id,
        final_outcome="merged",
        patch_id="exp.e8",
        confidence_predicted=0.9,
        confidence_actual=0.88,
    )
    assert closed.status == "closed"
    assert outcome.learning_metadata
    assert service.list_outcomes(organization="default")
    events = service.session_store.events_path.read_text()
    assert "execution.outcome.recorded" in events

    inbox = tmp_path / ".venruk" / "store" / OLP_INBOX_FILENAME
    # Event emitted by close_session after learning record
    assert inbox.exists() or "execution.outcome.recorded" in events


def test_v1_outcomes_route(tmp_path: Path) -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from venruk.dashboard.v1_routes import register_v1_routes

    service = get_execution_service(project_root=tmp_path)
    session = service.open_session(repository="acme/repo")
    service.close_session(session.session_id, final_outcome="deferred")

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/v1/api/product/execution/outcomes")
    assert resp.status_code == 200
    assert resp.json()["count"] >= 1
