"""EEP Phase E4 gate — validation extension + confidence engine."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import pytest

from venruk.product.execution import (
    ExecutionConfidenceEngine,
    ExecutionValidationRuntime,
    PatchCandidate,
    get_execution_service,
    reset_execution_service,
)
from venruk.product.execution.models import ValidationResult

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_execution_service()
    yield
    reset_execution_service()


@dataclass
class _Location:
    file_path: str = ""
    start_line: int = 1


@dataclass
class _Finding:
    id: str
    title: str = "issue"
    description: str = "desc"
    severity: str = "high"
    category: str = "security"
    rule_id: str = "SEC-001"
    location: _Location = field(default_factory=_Location)
    metadata: dict[str, Any] = field(default_factory=dict)


_DIFF = """--- a/app.py
+++ b/app.py
@@ -1 +1 @@
-password = "x"
+password = os.getenv("SECRET_KEY")
"""

_BAD_ARCH_DIFF = """--- a/app.py
+++ b/app.py
@@ -1,2 +1,3 @@
 x = 1
+from venruk.scanners.sast import run
 y = 2
"""


def _candidate(diff: str = _DIFF) -> PatchCandidate:
    return PatchCandidate(
        patch_id="exp.test",
        fix_plan_id="fp1",
        rank=1,
        diff=diff,
        generation_confidence=0.85,
        security_impact="positive",
    )


# ── ExecutionValidationRuntime ─────────────────────────────────────────────────

def test_validation_arch_stage_rejects_forbidden_imports(tmp_path: Path) -> None:
    runtime = ExecutionValidationRuntime(tmp_path)
    result = runtime.validate(_candidate(_BAD_ARCH_DIFF), _Finding(id="f1"))
    assert result.architecture is False
    assert "forbidden imports" in result.details["architecture"]


def test_validation_benchmark_stage_rejects_oversized_diff(tmp_path: Path) -> None:
    huge = _DIFF + "\n".join(f"+line {i}" for i in range(250))
    runtime = ExecutionValidationRuntime(tmp_path, max_diff_lines=50)
    result = runtime.validate(_candidate(huge), _Finding(id="f1"))
    assert result.benchmarks is False


def test_validation_runs_pipeline_when_file_exists(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    finding = _Finding(id="f1", location=_Location("app.py"), rule_id="SEC-001")

    class _StubPipeline:
        def validate(self, finding: Any, patched: str) -> Any:
            from venruk.intelligence.fix_validation import FixValidationResult

            return FixValidationResult(
                level1_pass=True,
                level2_pass=True,
                level3_pass=True,
                level4_pass=True,
                confidence_score=100,
                status="Safe For PR",
            )

    runtime = ExecutionValidationRuntime(tmp_path)
    monkeypatch.setattr(runtime, "_pipeline", _StubPipeline())
    result = runtime.validate(_candidate(), finding)
    assert result.compile is True
    assert result.tests is True
    assert result.security is True
    assert result.regression is True
    assert result.passed is True


def test_validation_result_dto_version() -> None:
    vr = ValidationResult(patch_id="exp.a", passed=True, compile=True)
    assert vr.to_dict()["version"] == "validation-result/1.0"


# ── ExecutionConfidenceEngine ──────────────────────────────────────────────────

def test_confidence_auto_apply_at_high_score() -> None:
    engine = ExecutionConfidenceEngine()
    validation = ValidationResult(
        patch_id="exp.a",
        compile=True,
        tests=True,
        security=True,
        architecture=True,
        benchmarks=True,
        regression=True,
        quality_gates=True,
        passed=True,
    )
    score = engine.score(
        _candidate(),
        validation,
        root_cause_confidence=0.95,
    )
    assert score.overall >= 0.90
    assert score.recommended_action == "auto_apply"


def test_confidence_discard_when_validation_fails() -> None:
    engine = ExecutionConfidenceEngine()
    validation = ValidationResult(patch_id="exp.a", passed=False)
    score = engine.score(_candidate(), validation)
    assert score.recommended_action == "discard"


def test_confidence_human_review_in_mid_band() -> None:
    engine = ExecutionConfidenceEngine(auto_apply_threshold=0.99, review_threshold=0.50)
    validation = ValidationResult(
        patch_id="exp.a",
        compile=True,
        tests=False,
        security=True,
        architecture=True,
        benchmarks=True,
        regression=True,
        quality_gates=False,
        passed=True,
    )
    score = engine.score(_candidate(), validation, root_cause_confidence=0.7)
    assert score.recommended_action == "human_review"


def test_confidence_dto_version() -> None:
    engine = ExecutionConfidenceEngine()
    validation = ValidationResult(patch_id="exp.a", passed=False)
    assert engine.score(_candidate(), validation).to_dict()["version"] == "confidence-score/1.0"


# ── Facade end-to-end (E4) ─────────────────────────────────────────────────────

def test_facade_validate_patch_emits_event(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')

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

    service = get_execution_service(project_root=tmp_path)
    monkeypatch.setattr(service._validator, "_pipeline", _StubPipeline())

    session = service.open_session(repository="acme/repo")
    session = service._sessions.transition(session, "analyzing")
    session = service._sessions.transition(session, "planning")
    session = service._sessions.transition(session, "patching")
    finding = _Finding(id="f1", location=_Location("app.py"))

    result = service.validate_patch(session.session_id, _candidate(), finding)
    assert result["validation"]["passed"] is True
    assert result["confidence"]["recommended_action"] in (
        "auto_apply", "human_review", "discard"
    )
    assert "execution.patch.validated" in service.session_store.events_path.read_text()


def test_v1_validate_route(tmp_path: Path, monkeypatch) -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from venruk.dashboard.v1_routes import register_v1_routes

    (tmp_path / "app.py").write_text('password = "x"\n')
    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    service = get_execution_service(project_root=tmp_path)

    class _StubPipeline:
        def validate(self, finding: Any, patched: str) -> Any:
            from venruk.intelligence.fix_validation import FixValidationResult

            return FixValidationResult(level1_pass=True, level2_pass=True,
                                       level3_pass=True, level4_pass=True)

    monkeypatch.setattr(service._validator, "_pipeline", _StubPipeline())

    session = service.open_session(repository="acme/repo")
    session = service._sessions.transition(session, "analyzing")
    session = service._sessions.transition(session, "planning")
    session = service._sessions.transition(session, "patching")

    resp = client.post(
        "/v1/api/product/execution/patches/exp.test/validate",
        json={
            "session_id": session.session_id,
            "patch_id": "exp.test",
            "fix_plan_id": "fp1",
            "rank": 1,
            "diff": _DIFF,
            "generation_confidence": 0.85,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["schema"] == "validation-result/1.0"
    assert "confidence" in body
