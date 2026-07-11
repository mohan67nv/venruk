"""OLP Phase L4 gate — confidence calibration + P12 closed-loop."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.intelligence.fleet_pattern_aggregator import reset_fleet_pattern_aggregator
from venruk.product.execution import get_execution_service, reset_execution_service
from venruk.product.execution.learning import reset_learning_stub_registry
from venruk.product.execution.models import PatchCandidate, ValidationResult
from venruk.product.execution.confidence import ExecutionConfidenceEngine
from venruk.product.learning import (
    CALIBRATION_MODEL_VERSION,
    CalibrationModel,
    ConfidenceCalibrator,
    DEFAULT_CALIBRATION_MIN_SAMPLES,
    OutcomeRecord,
    resolve_calibration_factor,
    get_learning_service,
    reset_learning_service,
    reset_outcome_runtime_registry,
)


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


def _calibration_outcomes(
    org: str,
    *,
    count: int = DEFAULT_CALIBRATION_MIN_SAMPLES,
    predicted: float = 0.9,
    actual: float = 0.5,
) -> list[OutcomeRecord]:
    return [
        OutcomeRecord.build(
            source="api",
            organization=org,
            outcome_id=f"out.cal.{i}",
            issue_type="ci_lint",
            root_cause_ref=f"lint issue {i}",
            final_outcome="improvement",
            confidence_predicted=predicted,
            validation_results={"confidence_actual": actual},
        )
        for i in range(count)
    ]


def test_calibration_model_roundtrip() -> None:
    model = CalibrationModel.build(
        organization="org-l4",
        sample_n=25,
        curve_points=({"bin": "0.8-1.0", "predicted_mean": 0.9, "actual_mean": 0.5, "count": 25},),
        reliability_score=0.82,
        calibration_factor=0.56,
    )
    restored = CalibrationModel.from_dict(model.to_dict())
    assert restored.model_version == model.model_version
    assert restored.calibration_factor == pytest.approx(0.56, abs=0.01)
    assert restored.schema_version == CALIBRATION_MODEL_VERSION


def test_calibrator_skips_update_below_min_samples(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_CALIBRATION", "true")
    store = get_learning_service(project_root=tmp_path).repository
    calibrator = ConfidenceCalibrator(tmp_path, store=store)

    outcomes = _calibration_outcomes("org-l4", count=5)
    from venruk.product.learning.prediction_validation import PredictionValidator

    verdicts = list(PredictionValidator().validate_batch(outcomes, organization="org-l4").verdicts)
    result = calibrator.fit(verdicts, organization="org-l4")

    assert result.updated is False
    assert result.reason == "insufficient_samples"
    assert store.get_active_calibration("org-l4") is None


def test_calibrator_fits_and_emits_event(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_CALIBRATION", "true")
    service = get_learning_service(project_root=tmp_path)
    for record in _calibration_outcomes("org-l4"):
        service.ingest_outcome(record)

    summary = service.run_learning(organization="org-l4")
    assert summary.calibration_updates_n == 1

    model = service.repository.get_active_calibration("org-l4")
    assert model is not None
    assert model.sample_n >= DEFAULT_CALIBRATION_MIN_SAMPLES
    assert model.calibration_factor < 1.0
    assert "learning.calibration.updated" in service.repository.events_path.read_text()


def test_resolve_calibration_factor_returns_one_when_flag_off(tmp_path: Path) -> None:
    service = get_learning_service(project_root=tmp_path)
    for record in _calibration_outcomes("org-l4"):
        service.ingest_outcome(record)
    service.run_learning(organization="org-l4")

    assert resolve_calibration_factor(tmp_path, organization="org-l4") == 1.0


def test_p12_closed_loop_confidence_drops_with_calibration(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_CALIBRATION", "true")
    service = get_learning_service(project_root=tmp_path)
    for record in _calibration_outcomes("org-l4"):
        service.ingest_outcome(record)
    service.run_learning(organization="org-l4")

    factor = resolve_calibration_factor(tmp_path, organization="org-l4")
    assert factor < 1.0

    candidate = PatchCandidate(
        patch_id="exp.cal",
        fix_plan_id="fp1",
        rank=1,
        diff="--- a/app.py\n+++ b/app.py\n",
        generation_confidence=0.85,
    )
    validation = ValidationResult(
        patch_id="exp.cal",
        compile=True,
        tests=True,
        security=True,
        architecture=True,
        benchmarks=True,
        regression=True,
        passed=True,
    )

    baseline = ExecutionConfidenceEngine().score(candidate, validation, root_cause_confidence=0.7)
    calibrated = ExecutionConfidenceEngine(calibration_factor=factor).score(
        candidate, validation, root_cause_confidence=0.7
    )
    assert calibrated.overall < baseline.overall


def test_execution_facade_uses_calibration_factor(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_CALIBRATION", "true")
    (tmp_path / "app.py").write_text('password = "x"\n')

    learning = get_learning_service(project_root=tmp_path)
    for record in _calibration_outcomes("default"):
        learning.ingest_outcome(record)
    learning.run_learning(organization="default")

    class _StubPipeline:
        def validate(self, finding: Any, patched: str) -> Any:
            from venruk.intelligence.fix_validation import FixValidationResult

            return FixValidationResult(
                level1_pass=True,
                level2_pass=True,
                level3_pass=True,
                level4_pass=True,
                confidence_score=100,
            )

    class _Finding:
        def __init__(self, fid: str) -> None:
            self.id = fid

    class _Location:
        def __init__(self, path: str) -> None:
            self.path = path

    execution = get_execution_service(project_root=tmp_path)
    monkeypatch.setattr(execution._validator, "_pipeline", _StubPipeline())

    session = execution.open_session(repository="acme/repo")
    session = execution._sessions.transition(session, "analyzing")
    session = execution._sessions.transition(session, "planning")
    session = execution._sessions.transition(session, "patching")
    finding = _Finding("f1")
    finding.location = _Location("app.py")

    candidate = PatchCandidate(
        patch_id="exp.facade",
        fix_plan_id="fp1",
        rank=1,
        diff="--- a/app.py\n+++ b/app.py\n",
        generation_confidence=0.85,
    )

    result = execution.validate_patch(session.session_id, candidate, finding)
    factor = resolve_calibration_factor(tmp_path, organization="default")
    baseline = ExecutionConfidenceEngine().score(
        candidate,
        ValidationResult(patch_id="exp.facade", passed=result["validation"]["passed"]),
        root_cause_confidence=0.0,
    )
    assert factor < 1.0
    assert result["confidence"]["overall"] < baseline.overall


def test_v1_calibration_route(tmp_path: Path, monkeypatch) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    monkeypatch.setenv("VENRUK_PRODUCT_LEARNING_CALIBRATION", "true")
    service = get_learning_service(project_root=tmp_path)
    for record in _calibration_outcomes("org-l4"):
        service.ingest_outcome(record)
    service.run_learning(organization="org-l4")

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.get(
        "/v1/api/product/learning/calibration",
        params={"organization": "org-l4"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["schema"] == CALIBRATION_MODEL_VERSION
    assert body["calibration"]["active"] is not None
    assert body["calibration"]["calibration_factor"] < 1.0
