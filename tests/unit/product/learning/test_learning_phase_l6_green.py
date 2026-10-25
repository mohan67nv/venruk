"""OLP Phase L6 gate — lesson publishing, Gen10 readiness, program sign-off."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.intelligence.fleet_pattern_aggregator import reset_fleet_pattern_aggregator
from venruk.product.execution import reset_execution_service
from venruk.product.execution.learning import reset_learning_stub_registry
from venruk.product.knowledge import get_knowledge_service, reset_knowledge_service
from venruk.product.knowledge.sync import reset_sync_subscriber_registry
from venruk.product.learning import (
    GEN10_READINESS_VERSION,
    OutcomeRecord,
    lesson_object_id,
    publish_lesson_to_knowledge,
    wisdom_to_knowledge_object,
    get_learning_service,
    reset_learning_service,
    reset_outcome_runtime_registry,
)
from venruk.product.learning.memory_update import MemoryUpdateService
from venruk.product.learning.models import WisdomEntry
from venruk.platform.event_bus import reset_outcome_event_bus


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_learning_service()
    reset_knowledge_service()
    reset_outcome_runtime_registry()
    reset_learning_stub_registry()
    reset_execution_service()
    reset_fleet_pattern_aggregator()
    reset_sync_subscriber_registry()
    reset_outcome_event_bus()
    yield
    reset_learning_service()
    reset_knowledge_service()
    reset_outcome_runtime_registry()
    reset_learning_stub_registry()
    reset_execution_service()
    reset_fleet_pattern_aggregator()
    reset_sync_subscriber_registry()
    reset_outcome_event_bus()


def _lesson_outcomes(org: str, n: int = 4) -> list[OutcomeRecord]:
    return [
        OutcomeRecord.build(
            source="api",
            organization=org,
            issue_type="ci_lint",
            root_cause_ref="missing ruff directive in workflow",
            final_outcome="improvement",
            outcome_id=f"out.l6.{i}",
        )
        for i in range(n)
    ]


def test_wisdom_maps_to_knowledge_object() -> None:
    entry = WisdomEntry.build(
        statement="Prefer incremental CI lint fixes",
        category="ci_practice",
        supporting_outcomes_n=4,
        evidence_refs=("out.1", "out.2"),
        confidence=0.82,
        org_scope="org-l6",
        pattern_id="pat.1",
        lesson_id="les.test.1",
    )
    obj = wisdom_to_knowledge_object(entry)
    assert obj.type == "decision"
    assert obj.body["kind"] == "engineering_wisdom"
    assert obj.object_id == lesson_object_id("les.test.1")


def test_lesson_publishes_to_knowledge_repository(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    learning = get_learning_service(project_root=tmp_path)
    knowledge = get_knowledge_service(project_root=tmp_path)
    for record in _lesson_outcomes("org-l6"):
        learning.ingest_outcome(record)
    learning.run_learning(organization="org-l6")

    lessons = learning.list_wisdom(organization="org-l6", status="active")
    assert lessons
    lesson = lessons[0]
    published = publish_lesson_to_knowledge(tmp_path, lesson)
    assert published is not None
    stored = knowledge.repository.get(published.object_id)
    assert stored is not None
    assert stored.body["lesson_id"] == lesson.lesson_id
    events = knowledge.repository._events_path.read_text()  # noqa: SLF001
    assert "knowledge.object.created" in events or "knowledge.object.refreshed" in events


def test_learning_run_publishes_lessons_when_knowledge_on(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    learning = get_learning_service(project_root=tmp_path)
    knowledge = get_knowledge_service(project_root=tmp_path)
    for record in _lesson_outcomes("org-l6"):
        learning.ingest_outcome(record)
    learning.run_learning(organization="org-l6")

    lesson_objs = [
        o
        for o in knowledge.repository.list_all()
        if o.body.get("kind") == "engineering_wisdom"
    ]
    assert len(lesson_objs) >= 1


def test_retired_lesson_marks_knowledge_object_stale(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    entry = WisdomEntry.build(
        statement="Stale lesson",
        category="process",
        supporting_outcomes_n=3,
        evidence_refs=("out.1",),
        confidence=0.8,
        org_scope="org-l6",
        lesson_id="les.retire.1",
        status="active",
    )
    publish_lesson_to_knowledge(tmp_path, entry)
    retired = entry.with_status("retired")
    publish_lesson_to_knowledge(tmp_path, retired)
    knowledge = get_knowledge_service(project_root=tmp_path)
    stored = knowledge.repository.get(lesson_object_id("les.retire.1"))
    assert stored is not None
    assert stored.stale is True


def test_single_memory_store_path(tmp_path: Path) -> None:
    service = get_learning_service(project_root=tmp_path)
    service.ingest_outcome(_lesson_outcomes("org-l6")[0])
    memory = MemoryUpdateService(tmp_path)
    assert memory.memory_path.name == "engineering_memory.jsonl"
    assert memory.memory_path.parent.name == "store"
    assert memory.memory_count() >= 1


def test_gen10_readiness_report_payload(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    service = get_learning_service(project_root=tmp_path)
    for record in _lesson_outcomes("org-l6"):
        service.ingest_outcome(record)
    service.run_learning(organization="org-l6")

    report = service.readiness_report()
    assert report["schema_version"] == GEN10_READINESS_VERSION
    assert report["gen10_guard_pass"] is True
    assert report["gen10_implemented"] is False
    assert report["evidence_volume"]["outcome_count"] >= 4
    assert report["wisdom_coverage"]["active"] >= 1


def test_v1_readiness_route(tmp_path: Path, monkeypatch) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_WISDOM", "true")
    service = get_learning_service(project_root=tmp_path)
    for record in _lesson_outcomes("org-l6"):
        service.ingest_outcome(record)
    service.run_learning(organization="org-l6")

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.get("/v1/api/product/learning/readiness")
    assert resp.status_code == 200
    body = resp.json()
    assert body["schema"] == GEN10_READINESS_VERSION
    assert body["readiness"]["gen10_guard_pass"] is True
