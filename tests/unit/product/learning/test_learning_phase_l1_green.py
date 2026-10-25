"""OLP Phase L1 gate — outcome spine, memory binding, seed corpus, facade."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.product.feature_flags import is_product_enabled
from venruk.product.learning import (
    OUTCOME_RECORD_VERSION,
    OUTCOME_SOURCES,
    OUTCOME_STATES,
    OutcomeRecord,
    LearningRepository,
    MemoryUpdateService,
    get_learning_service,
    reset_learning_service,
    reset_outcome_runtime_registry,
)
from venruk.product.learning.outcome_runtime import OutcomeRuntime
from venruk.product.registry import get_product_registry, reset_product_registry
from venruk.product.execution.learning import (
    ExecutionLearningRuntime,
    reset_learning_stub_registry,
)

SEED_SOURCE = Path("docs/engineering/pr_issue_learning_dataset.json")


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_learning_service()
    reset_product_registry()
    reset_outcome_runtime_registry()
    reset_learning_stub_registry()
    yield
    reset_learning_service()
    reset_product_registry()
    reset_outcome_runtime_registry()
    reset_learning_stub_registry()


# ── Models ─────────────────────────────────────────────────────────────────────

def test_outcome_sources_and_states() -> None:
    assert "execution" in OUTCOME_SOURCES
    assert "seed_corpus" in OUTCOME_SOURCES
    assert OUTCOME_STATES == ("ingested", "memorized", "analyzed")


def test_outcome_record_roundtrip() -> None:
    record = OutcomeRecord.build(
        source="api",
        organization="org-1",
        repository="acme/repo",
        issue_type="ci_lint",
        root_cause_ref="missing import",
        final_outcome="improvement",
    )
    restored = OutcomeRecord.from_dict(record.to_dict())
    assert restored == record
    assert restored.schema_version == OUTCOME_RECORD_VERSION


def test_from_execution_event_normalizes_metadata() -> None:
    record = OutcomeRecord.from_execution_event(
        organization_id="org-1",
        metadata={
            "session_id": "exs.abc",
            "patch_id": "exp.1",
            "repo": "acme/repo",
            "final_outcome": "merged",
            "confidence_predicted": 0.9,
            "confidence_actual": 0.85,
        },
    )
    assert record.source == "execution"
    assert record.execution_ref == "exs.abc"
    assert record.repository == "acme/repo"
    assert record.final_outcome == "merged"


# ── Outcome runtime + memory ───────────────────────────────────────────────────

def test_ingest_persists_outcome_and_memory(tmp_path: Path) -> None:
    runtime = OutcomeRuntime(tmp_path)
    record = OutcomeRecord.build(
        source="api",
        organization="org-1",
        issue_type="ci_test_regression",
        root_cause_ref="stale assertion",
        final_outcome="improvement",
    )
    stored = runtime.ingest(record)
    assert stored.state == "memorized"
    assert stored.learning_metadata.get("memory_id")

    repo = LearningRepository(tmp_path)
    assert repo.get(stored.outcome_id) is not None
    events = repo.events_path.read_text()
    assert "learning.outcome.ingested" in events

    mem = MemoryUpdateService(tmp_path)
    assert mem.memory_count() >= 1


def test_event_consumer_ingests_execution_outcome(tmp_path: Path) -> None:
    OutcomeRuntime(tmp_path)
    from venruk.platform.event_bus import get_outcome_event_bus
    from venruk.platform.outcome_contracts import OutcomeEvent

    get_outcome_event_bus().publish(
        OutcomeEvent(
            organization_id="org-1",
            recommendation_id="exs.event",
            recommendation_title="execution.outcome.recorded",
            outcome_type="execution.outcome.recorded",
            source="test",
            metadata={
                "session_id": "exs.event",
                "repo": "acme/repo",
                "final_outcome": "merged",
                "confidence_predicted": 0.8,
            },
        )
    )
    service = get_learning_service(project_root=tmp_path)
    outcomes = service.list_outcomes(organization="org-1")
    assert len(outcomes) == 1
    assert outcomes[0].source == "execution"


def test_seed_corpus_ingested_idempotently(tmp_path: Path) -> None:
    seed_dest = tmp_path / "docs" / "engineering"
    seed_dest.mkdir(parents=True)
    shutil.copy(SEED_SOURCE, seed_dest / "pr_issue_learning_dataset.json")

    service = get_learning_service(project_root=tmp_path)
    first = service.ingest_seed_corpus()
    second = service.ingest_seed_corpus()

    assert first.ingested > 0
    assert second.ingested == 0
    assert second.skipped >= first.ingested
    seed_outcomes = service.list_outcomes(source="seed_corpus")
    assert len(seed_outcomes) == first.ingested
    cov = service.coverage()
    assert cov["seed_entries_ingested"] == first.ingested
    assert cov["memorized_count"] >= first.ingested


# ── Flags + registry ───────────────────────────────────────────────────────────

def test_learning_flags_registered() -> None:
    assert is_product_enabled("product.learning") is True
    assert is_product_enabled("product.learning.calibration") is False
    assert is_product_enabled("product.learning.wisdom") is False


def test_pc08_registered_in_product_catalog() -> None:
    rec = get_product_registry().get("PC-08")
    assert rec.package == "venruk.product.learning"
    assert rec.feature_flag == "product.learning"
    assert "ENG-0004" in rec.consumes_eng
    assert "ENG-0109" in rec.consumes_eng


# ── Routes ─────────────────────────────────────────────────────────────────────

def test_v1_learning_outcomes_route(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.post(
        "/v1/api/product/learning/outcomes",
        json={
            "source": "api",
            "organization": "org-1",
            "issue_type": "ci_lint",
            "root_cause_ref": "ruff",
            "final_outcome": "improvement",
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["schema"] == OUTCOME_RECORD_VERSION
    assert body["outcome"]["state"] == "memorized"

    listed = client.get("/v1/api/product/learning/outcomes")
    assert listed.status_code == 200
    assert listed.json()["count"] >= 1


def test_v1_learning_seed_route(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    seed_dest = tmp_path / "docs" / "engineering"
    seed_dest.mkdir(parents=True)
    shutil.copy(SEED_SOURCE, seed_dest / "pr_issue_learning_dataset.json")

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.post("/v1/api/product/learning/seed", json={})
    assert resp.status_code == 200
    assert resp.json()["result"]["ingested"] > 0


def test_eep_learning_runtime_registers_olp_consumer(tmp_path: Path) -> None:
    ExecutionLearningRuntime(tmp_path)
    service = get_learning_service(project_root=tmp_path)
    from venruk.platform.event_bus import get_outcome_event_bus
    from venruk.platform.outcome_contracts import OutcomeEvent

    get_outcome_event_bus().publish(
        OutcomeEvent(
            organization_id="default",
            recommendation_id="exs.eep",
            recommendation_title="execution.outcome.recorded",
            outcome_type="execution.outcome.recorded",
            source="test",
            metadata={"session_id": "exs.eep", "final_outcome": "deferred"},
        )
    )
    assert len(service.list_outcomes()) >= 1
