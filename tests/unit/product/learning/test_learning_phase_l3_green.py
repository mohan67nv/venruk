"""OLP Phase L3 gate — recommendation and prediction validation loops."""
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
    VALIDATION_VERDICT_VERSION,
    OutcomeRecord,
    PredictionValidator,
    RecommendationValidator,
    ValidationVerdict,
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


def _validation_outcomes(org: str) -> list[OutcomeRecord]:
    return [
        OutcomeRecord.build(
            source="api",
            organization=org,
            outcome_id="out.rec.accept",
            execution_ref="rec.fix-ruff",
            issue_type="ci_lint",
            root_cause_ref="missing ruff config",
            final_outcome="improvement",
            confidence_predicted=0.9,
            validation_results={"confidence_actual": 0.95},
            learning_metadata={
                "recommendation_ref": "rec.fix-ruff",
                "recommendation_title": "Add ruff to CI",
            },
        ),
        OutcomeRecord.build(
            source="api",
            organization=org,
            outcome_id="out.rec.reject",
            execution_ref="rec.skip-test",
            issue_type="ci_test_regression",
            root_cause_ref="stale snapshot assertion",
            final_outcome="rejected",
            confidence_predicted=0.8,
            validation_results={"confidence_actual": 0.1},
            learning_metadata={
                "recommendation_ref": "rec.skip-test",
                "recommendation_title": "Skip flaky test",
            },
        ),
        OutcomeRecord.build(
            source="api",
            organization=org,
            outcome_id="out.pred.regression",
            issue_type="ci_dogfood_gate",
            root_cause_ref="import law violation",
            final_outcome="regression",
            confidence_predicted=0.85,
            validation_results={"confidence_actual": 0.0},
            learning_metadata={"recommendation_ref": "rec.dogfood"},
        ),
    ]


def test_validation_verdict_roundtrip() -> None:
    verdict = ValidationVerdict.build(
        target_kind="prediction",
        target_ref="pred.ci_lint.out.1",
        verdict="accepted",
        confidence_predicted=0.9,
        confidence_actual=0.95,
        outcome_id="out.1",
    )
    restored = ValidationVerdict.from_dict(verdict.to_dict())
    assert restored.verdict_id == verdict.verdict_id
    assert restored.accuracy == pytest.approx(0.95, abs=0.01)


def test_recommendation_validator_wires_feedback_engine() -> None:
    fabric = LearningFabric()
    validator = RecommendationValidator(fabric)
    outcomes = _validation_outcomes("org-l3")
    result = validator.validate_batch(outcomes, organization="org-l3")

    assert len(result.verdicts) == 3
    assert result.accepted >= 1
    assert result.rejected >= 1
    assert result.regressions >= 1
    assert len(fabric._feedback_engine.all_feedback()) >= 3


def test_prediction_validator_backtests_confidence() -> None:
    validator = PredictionValidator()
    outcomes = _validation_outcomes("org-l3")
    result = validator.validate_batch(outcomes, organization="org-l3")

    assert len(result.verdicts) == 3
    assert result.mean_accuracy > 0
    assert all(v.target_kind == "prediction" for v in result.verdicts)
    assert result.regressions >= 1


def test_learning_run_closes_both_validation_loops(tmp_path: Path) -> None:
    service = get_learning_service(project_root=tmp_path)
    for record in _validation_outcomes("org-l3"):
        service.ingest_outcome(record)

    summary = service.run_learning(organization="org-l3")
    assert summary.validations_accepted >= 1
    assert summary.validations_rejected >= 1
    assert summary.validations_regressions >= 1

    report = service.validation_report(organization="org-l3")
    assert report["summary"]["total"] >= 6
    assert report["summary"]["recommendation"]["count"] >= 3
    assert report["summary"]["prediction"]["count"] >= 3

    events = service.repository.events_path.read_text()
    assert "learning.recommendation.validated" in events
    assert "learning.prediction.validated" in events


def test_fabric_adjusted_recommendation_reflects_feedback(tmp_path: Path) -> None:
    fabric = LearningFabric()
    runtime_outcomes = _validation_outcomes("org-l3")
    rec_validator = RecommendationValidator(fabric)
    rec_validator.validate_batch(runtime_outcomes, organization="org-l3")

    adjusted = fabric.adjusted_recommendation(
        "rec.fix-ruff", "Add ruff to CI", original_confidence=0.8
    )
    assert adjusted.adjusted_confidence >= 0.8
    assert adjusted.feedback_count >= 1


def test_v1_validation_route(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    service = get_learning_service(project_root=tmp_path)
    for record in _validation_outcomes("org-l3"):
        service.ingest_outcome(record)
    service.run_learning(organization="org-l3")

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.get("/v1/api/product/learning/validation", params={"organization": "org-l3"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["schema"] == VALIDATION_VERDICT_VERSION
    assert body["validation"]["summary"]["recommendation"]["count"] >= 3
    assert body["validation"]["summary"]["prediction"]["mean_accuracy"] > 0
