"""EEP Phase E1 gate — session, models, store, facade, flags, registry, routes."""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.product.execution import (
    OUTCOME_KINDS,
    SESSION_STATES,
    EngineeringOutcome,
    EngineeringSession,
    get_execution_service,
    reset_execution_service,
)
from venruk.product.execution.models import is_valid_session_transition
from venruk.product.execution.session import (
    SessionRuntime,
    SessionStore,
    SessionTransitionError,
)
from venruk.product.feature_flags import is_product_enabled
from venruk.product.registry import get_product_registry, reset_product_registry


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_execution_service()
    reset_product_registry()
    yield
    reset_execution_service()
    reset_product_registry()


# ── Models ─────────────────────────────────────────────────────────────────────

def test_session_states_match_program_doc() -> None:
    assert SESSION_STATES == (
        "open", "analyzing", "planning", "patching", "validating",
        "awaiting_approval", "applying", "ci_watch", "closed", "failed",
    )


def test_session_transition_matrix() -> None:
    assert is_valid_session_transition("open", "analyzing")
    assert is_valid_session_transition("validating", "awaiting_approval")
    assert is_valid_session_transition("ci_watch", "patching")  # recovery loop
    assert not is_valid_session_transition("open", "applying")
    assert not is_valid_session_transition("closed", "open")


def test_session_roundtrip() -> None:
    session = EngineeringSession.open(repository="acme/repo", trigger="pr.opened")
    restored = EngineeringSession.from_dict(session.to_dict())
    assert restored == session


def test_outcome_rejects_unknown_kind() -> None:
    with pytest.raises(ValueError):
        EngineeringOutcome.build(session_id="s1", final_outcome="exploded")
    for kind in OUTCOME_KINDS:
        assert EngineeringOutcome.build(session_id="s1", final_outcome=kind).final_outcome == kind


# ── Store + runtime ────────────────────────────────────────────────────────────

def test_store_persists_latest_session_state(tmp_path: Path) -> None:
    store = SessionStore(tmp_path)
    runtime = SessionRuntime(store)
    session = runtime.open(repository="acme/repo")
    session = runtime.transition(session, "analyzing")
    loaded = store.get(session.session_id)
    assert loaded is not None
    assert loaded.status == "analyzing"
    assert store.list_ids() == [session.session_id]
    assert store.sessions_path == tmp_path / ".venruk" / "store" / "execution_sessions.jsonl"


def test_invalid_transition_raises(tmp_path: Path) -> None:
    runtime = SessionRuntime(SessionStore(tmp_path))
    session = runtime.open(repository="acme/repo")
    with pytest.raises(SessionTransitionError):
        runtime.transition(session, "applying")


def test_events_are_persisted(tmp_path: Path) -> None:
    store = SessionStore(tmp_path)
    runtime = SessionRuntime(store)
    session = runtime.open(repository="acme/repo")
    events = [
        json.loads(line)
        for line in store.events_path.read_text().splitlines()
        if line.strip()
    ]
    assert events[0]["event_type"] == "execution.session.opened"
    assert events[0]["payload"]["session_id"] == session.session_id


# ── Facade ─────────────────────────────────────────────────────────────────────

def test_facade_open_close_records_outcome(tmp_path: Path) -> None:
    service = get_execution_service(project_root=tmp_path)
    session = service.open_session(repository="acme/repo", trigger="cli")
    closed, outcome = service.close_session(
        session.session_id,
        final_outcome="deferred",
        confidence_predicted=0.8,
        confidence_actual=0.7,
    )
    assert closed.status == "closed"
    assert closed.outcome_id == outcome.outcome_id
    events = service.session_store.events_path.read_text()
    assert "execution.outcome.recorded" in events


def test_facade_close_unknown_session_raises(tmp_path: Path) -> None:
    service = get_execution_service(project_root=tmp_path)
    with pytest.raises(KeyError):
        service.close_session("exs.doesnotexist")


# ── Flags + registry ───────────────────────────────────────────────────────────

def test_execution_flags_registered_with_correct_defaults() -> None:
    assert is_product_enabled("product.execution") is True
    assert is_product_enabled("product.execution.auto_apply") is False
    assert is_product_enabled("product.execution.ci_recovery") is False


def test_pc06_registered_in_product_catalog() -> None:
    rec = get_product_registry().get("PC-06")
    assert rec.package == "venruk.product.execution"
    assert rec.feature_flag == "product.execution"
    assert "ENG-0111" in rec.consumes_eng  # ModelRouter-only LLM mandate
    assert rec.status == "partial"


# ── Routes ─────────────────────────────────────────────────────────────────────

def test_v1_execution_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("eval(input())\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    created = client.post(
        "/v1/api/product/execution/sessions",
        json={"repository": "acme/repo", "trigger": "api"},
    )
    assert created.status_code == 200
    body = created.json()
    assert body["schema"] == "engineering-session/1.0"
    sid = body["session"]["session_id"]

    fetched = client.get(f"/v1/api/product/execution/sessions/{sid}")
    assert fetched.status_code == 200
    assert fetched.json()["session"]["status"] == "open"

    bad = client.post(
        f"/v1/api/product/execution/sessions/{sid}/outcome",
        json={"final_outcome": "exploded"},
    )
    assert bad.status_code == 400

    outcome = client.post(
        f"/v1/api/product/execution/sessions/{sid}/outcome",
        json={"final_outcome": "deferred"},
    )
    assert outcome.status_code == 200
    assert outcome.json()["session"]["status"] == "closed"

    missing = client.get("/v1/api/product/execution/sessions/exs.nope")
    assert missing.status_code == 404


def test_v1_execution_routes_disabled_by_flag(tmp_path: Path, monkeypatch) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    monkeypatch.setenv("VENRUK_PRODUCT_EXECUTION", "false")
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post("/v1/api/product/execution/sessions", json={})
    assert resp.status_code == 404
