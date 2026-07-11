"""Sprint 9 — Product layer foundation + PC-01 Identity + PC-02 Voice/DDE guardrails."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.app.core_coordinator import reset_platform_core_coordinator
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.product.delight.guardrails import (
    ExperienceRequest,
    GuardrailPipeline,
    GuardrailRejection,
    GuardrailStage,
)
from venruk.product.feature_flags import is_product_enabled, product_flag_snapshot, PRODUCT_FLAGS
from venruk.product.identity import get_identity_service, reset_identity_service
from venruk.product.registry import get_product_registry, reset_product_registry
from venruk.product.voice import get_narrative_engine, reset_narrative_engine
from venruk.reasoning.coordinator import reset_reasoning_coordinator
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset() -> None:
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_product_registry, reset_identity_service, reset_narrative_engine,
    ):
        r()
    yield
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_product_registry, reset_identity_service, reset_narrative_engine,
    ):
        r()


def _workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("import os\nx = 1\n")
    return create_workspace(root, persist=False, notify_runtime=False), root


# ── Phase 9.0 — foundation ───────────────────────────────────────────────────

def test_product_registry_is_non_vpas_and_complete() -> None:
    reg = get_product_registry()
    ids = set(reg.list_ids())
    assert {"PC-01", "PC-02", "PC-03", "PC-04", "PC-05", "DDE"} <= ids
    data = reg.as_dict()
    assert data["registry_version"] == "product-capability-registry/1.0"


def test_product_feature_flags_default_on() -> None:
    snapshot = product_flag_snapshot()
    assert set(snapshot) == set(PRODUCT_FLAGS)
    # EEP sub-flags default OFF until Strategy Phases 2/3 ship (EEP program §22).
    default_off = {"product.execution.auto_apply", "product.execution.ci_recovery"}
    for flag, enabled in snapshot.items():
        assert enabled is (flag not in default_off)


def test_product_flag_disable_via_env(monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_IDENTITY", "false")
    assert is_product_enabled("product.identity") is False
    assert is_product_enabled("product.voice") is True


def test_product_layer_import_law() -> None:
    from tests.architecture.layer_import_law import validate_product_layer

    assert validate_product_layer() == []


# ── Phase 9.1 — PC-01 Engineering Identity ──────────────────────────────────

def test_pc01_identity_grounded_in_evidence(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    identity = get_identity_service(project_root=root).derive(ws)
    assert identity.repo_id == ws.repo_id
    assert identity.identity_level in {"Distinguished", "Senior", "Established", "Developing", "Emerging"}
    assert identity.evidence  # every identity cites evidence
    assert identity.version == "engineering-identity/1.0"


def test_pc01_share_card_has_no_secrets(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    card = get_identity_service(project_root=root).derive(ws).share_card()
    blob = str(card).lower()
    for marker in ("password", "secret", "api_key", "token"):
        assert marker not in blob
    assert card["schema"] == "identity_share_card/1.0"


# ── Phase 9.2 core — DDE Guardrails (§67) + Voice ───────────────────────────

def test_guardrail_requires_evidence() -> None:
    pipeline = GuardrailPipeline()
    with pytest.raises(GuardrailRejection) as exc:
        pipeline.validate(ExperienceRequest(kind="roast", evidence=(), confidence=1.0))
    assert exc.value.stage == GuardrailStage.EVIDENCE


def test_guardrail_blocks_low_confidence() -> None:
    pipeline = GuardrailPipeline()
    with pytest.raises(GuardrailRejection) as exc:
        pipeline.validate(ExperienceRequest(kind="story", evidence=("grade=A",), confidence=0.1))
    assert exc.value.stage == GuardrailStage.CONFIDENCE


def test_guardrail_enforces_enterprise_policy() -> None:
    pipeline = GuardrailPipeline()
    with pytest.raises(GuardrailRejection) as exc:
        pipeline.validate(
            ExperienceRequest(
                kind="roast", evidence=("grade=A",), confidence=0.9,
                disabled_experiences=frozenset({"roast"}),
            )
        )
    assert exc.value.stage == GuardrailStage.POLICY


def test_guardrail_blocks_humor_when_disabled() -> None:
    pipeline = GuardrailPipeline()
    with pytest.raises(GuardrailRejection) as exc:
        pipeline.validate(
            ExperienceRequest(kind="roast", evidence=("grade=A",), confidence=0.9, humor_allowed=False)
        )
    assert exc.value.stage == GuardrailStage.POLICY


def test_guardrail_blocks_secret_leak() -> None:
    pipeline = GuardrailPipeline()
    with pytest.raises(GuardrailRejection) as exc:
        pipeline.validate(
            ExperienceRequest(kind="story", evidence=("api_key=sk-12345",), confidence=0.9)
        )
    assert exc.value.stage == GuardrailStage.PRIVACY


def test_guardrail_never_targets_individuals() -> None:
    pipeline = GuardrailPipeline()
    with pytest.raises(GuardrailRejection) as exc:
        pipeline.validate(
            ExperienceRequest(
                kind="roast", evidence=("grade=A",), confidence=0.9,
                payload={"target": "developer_name"},
            )
        )
    assert exc.value.stage == GuardrailStage.SAFETY


def test_guardrail_passes_valid_experience() -> None:
    result = GuardrailPipeline().validate(
        ExperienceRequest(kind="story", evidence=("grade=A", "score=92"), confidence=0.95)
    )
    assert result.passed
    assert result.stage_reached == GuardrailStage.SAFETY


def test_pc02_narrative_preserves_facts(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    narrative = get_narrative_engine(project_root=root).narrative(ws, kind="story", tone="playful")
    assert narrative.facts  # facts preserved
    assert narrative.tone == "playful"
    # every fact appears verbatim in the rendered text (LLM Formatter §69)
    for fact in narrative.facts:
        assert fact in narrative.text


def test_pc02_executive_summary_professional(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    narrative = get_narrative_engine(project_root=root).executive_summary(ws)
    assert narrative.tone == "professional"
    assert "Executive Engineering Summary" in narrative.text


def test_pc02_narrative_rejected_when_disabled(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    engine = get_narrative_engine(project_root=root)
    with pytest.raises(GuardrailRejection):
        engine.narrative(ws, kind="roast", disabled_experiences=frozenset({"roast"}))


# ── v1 product routes ────────────────────────────────────────────────────────

def test_v1_product_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    catalog = client.get("/v1/api/product/catalog")
    assert catalog.status_code == 200
    assert catalog.json()["count"] >= 6

    identity = client.get("/v1/api/product/identity")
    assert identity.status_code == 200
    assert identity.json()["identity"]["repo_id"]

    share = client.get("/v1/api/product/identity/share")
    assert share.status_code == 200
    assert share.json()["share_card"]["schema"] == "identity_share_card/1.0"

    narrative = client.post("/v1/api/product/voice/narrative", json={"kind": "story", "tone": "professional"})
    assert narrative.status_code == 200
    assert narrative.json()["status"] == "ok"

    exec_summary = client.get("/v1/api/product/voice/executive-summary")
    assert exec_summary.status_code == 200
