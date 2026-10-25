"""EEP Phase E6 gate — trusted auto-fixes (product.execution.auto_apply)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import pytest

from venruk.product.execution import (
    GitRuntime,
    PatchCandidate,
    ValidationResult,
    get_execution_service,
    reset_execution_service,
)
from venruk.product.execution.confidence import ExecutionConfidenceEngine

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_execution_service()
    yield
    reset_execution_service()


@dataclass
class _Location:
    file_path: str = "app.py"


@dataclass
class _Finding:
    id: str = "f1"
    location: _Location = field(default_factory=_Location)


_DIFF = """--- a/app.py
+++ b/app.py
@@ -1 +1 @@
-password = "x"
+password = os.getenv("SECRET_KEY")
"""


def _candidate() -> PatchCandidate:
    return PatchCandidate(
        patch_id="exp.e6",
        fix_plan_id="fp1",
        rank=1,
        diff=_DIFF,
        generation_confidence=0.95,
        security_impact="positive",
    )


def _passed_validation() -> ValidationResult:
    return ValidationResult(
        patch_id="exp.e6",
        compile=True,
        tests=True,
        security=True,
        architecture=True,
        benchmarks=True,
        regression=True,
        quality_gates=True,
        passed=True,
    )


def _auto_confidence() -> Any:
    return ExecutionConfidenceEngine().score(
        _candidate(), _passed_validation(), root_cause_confidence=0.95
    )


def test_auto_apply_writes_file_when_flag_enabled(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    runtime = GitRuntime(tmp_path)
    result = runtime.apply(
        _candidate(),
        _Finding(),
        _passed_validation(),
        _auto_confidence(),
        actor="system",
        auto_apply_enabled=True,
    )
    assert result.status == "auto_applied"
    assert "SECRET_KEY" in (tmp_path / "app.py").read_text()
    assert result.remediation_id.startswith("rem.auto.")


def test_auto_apply_still_stages_when_flag_disabled(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    runtime = GitRuntime(tmp_path)
    result = runtime.apply(
        _candidate(),
        _Finding(),
        _passed_validation(),
        _auto_confidence(),
        actor="dev",
        auto_apply_enabled=False,
    )
    assert result.status == "awaiting_approval"
    assert (tmp_path / "app.py").read_text() == 'password = "x"\n'


def test_auto_apply_records_remediation_audit_trail(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    from venruk.fixes.autonomous import RemediationStore

    runtime = GitRuntime(tmp_path)
    result = runtime.apply(
        _candidate(),
        _Finding(),
        _passed_validation(),
        _auto_confidence(),
        actor="system",
        auto_apply_enabled=True,
    )
    record = RemediationStore(tmp_path).get(result.remediation_id)
    assert record is not None
    assert record.state == "approved"
    assert record.approved_by == "system:auto_apply"
    assert record.requires_human_review is False


def test_facade_apply_auto_applied_with_flag(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    from venruk.workspace import create_workspace

    monkeypatch.setenv("VENRUK_PRODUCT_EXECUTION_AUTO_APPLY", "true")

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

    ws = create_workspace(tmp_path, persist=False, notify_runtime=False)
    service = get_execution_service(project_root=tmp_path)
    monkeypatch.setattr(service._validator, "_pipeline", _StubPipeline())

    session = service.open_session(repository="acme/repo", workspace=ws)
    for state in ("analyzing", "planning", "patching", "validating"):
        session = service._sessions.transition(session, state)

    result = service.apply_patch(
        session.session_id,
        ws,
        _candidate(),
        _Finding(),
        actor="system",
    )
    assert result["auto_apply_used"] is True
    assert result["apply_result"]["status"] == "auto_applied"
    assert result["session"]["status"] == "ci_watch"
    events = service.session_store.events_path.read_text()
    assert "execution.patch.applied" in events
    assert '"auto_applied": true' in events or "'auto_applied': True" in events
