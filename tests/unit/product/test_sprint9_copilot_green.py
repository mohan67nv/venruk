"""Sprint 9 Phase 9.3 — PC-04 Engineering Copilot product facade."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.app.core_coordinator import reset_platform_core_coordinator
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.product.copilot import get_copilot_service, reset_copilot_service
from venruk.product.registry import get_product_registry, reset_product_registry
from venruk.reasoning.coordinator import reset_reasoning_coordinator
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset() -> None:
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_product_registry, reset_copilot_service,
    ):
        r()
    yield
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_product_registry, reset_copilot_service,
    ):
        r()


def _workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("import os\neval(os.environ['X'])\n")
    return create_workspace(root, persist=False, notify_runtime=False), root


def test_pc04_registered_partial() -> None:
    rec = get_product_registry().get("PC-04")
    assert rec.status == "partial"
    assert rec.package == "venruk.product.copilot"


def test_pc04_explain_grounded_facts_and_recommendations(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    answer = get_copilot_service(project_root=root).explain(ws, topic="health")
    assert answer.has_evidence is True
    assert answer.grounded is True
    assert answer.facts  # facts derived from intelligence
    assert answer.citations
    assert answer.reasoning_trace_id.startswith("rtrace-")
    # facts and recommendations kept distinct (spec Safety Rules)
    assert set(answer.facts).isdisjoint(set(answer.recommendations))
    assert answer.version == "product-copilot-answer/1.0"


def test_pc04_explain_answer_distinguishes_facts_from_recommendations(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    answer = get_copilot_service(project_root=root).explain(ws, topic="security")
    assert "evidence shows" in answer.answer
    for fact in answer.facts:
        assert fact in answer.answer


def test_pc04_chat_uses_kernel_without_inventing(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)

    class _FakeConfidence:
        score = 0.9

    class _FakeResponse:
        has_evidence = True
        confidence = _FakeConfidence()

        @property
        def answer(self) -> str:
            return "Grounded answer."

        @property
        def citation_labels(self) -> tuple[str, ...]:
            return ("finding:CC-1",)

    class _FakeKernel:
        def ask(self, query: str, *, session_id=None, **kwargs):
            del kwargs
            return _FakeResponse()

    svc = get_copilot_service(project_root=root)
    svc._kernel = _FakeKernel()  # inject deterministic kernel
    answer = svc.chat("Why is this repo unhealthy?")
    assert answer.has_evidence is True
    assert answer.confidence == 0.9
    assert answer.citations == ("finding:CC-1",)


def test_v1_copilot_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    explain = client.get("/v1/api/product/copilot/explain", params={"topic": "health"})
    assert explain.status_code == 200
    assert explain.json()["answer"]["has_evidence"] is True

    catalog = client.get("/v1/api/product/catalog")
    pc04 = next(c for c in catalog.json()["capabilities"] if c["product_id"] == "PC-04")
    assert pc04["status"] == "partial"


def test_v1_copilot_disabled_returns_404(tmp_path: Path, monkeypatch) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    monkeypatch.setenv("VENRUK_PRODUCT_COPILOT", "false")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.get("/v1/api/product/copilot/explain")
    assert resp.status_code == 404
