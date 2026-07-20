"""EEP Phase E5 gate — Git Runtime assisted fixes (RemediationStore-gated)."""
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
from venruk.product.execution.git_runtime import GitApplyResult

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
    start_line: int = 1


@dataclass
class _Finding:
    id: str = "f1"
    title: str = "Hardcoded secret"
    rule_id: str = "SEC-001"
    location: _Location = field(default_factory=_Location)


_DIFF = """--- a/app.py
+++ b/app.py
@@ -1 +1 @@
-password = "x"
+password = os.getenv("SECRET_KEY")
"""


def _candidate() -> PatchCandidate:
    return PatchCandidate(
        patch_id="exp.e5",
        fix_plan_id="fp1",
        rank=1,
        diff=_DIFF,
        generation_confidence=0.85,
        security_impact="positive",
    )


def _passed_validation() -> ValidationResult:
    return ValidationResult(
        patch_id="exp.e5",
        compile=True,
        tests=True,
        security=True,
        architecture=True,
        benchmarks=True,
        regression=True,
        quality_gates=True,
        passed=True,
    )


def _high_confidence() -> Any:
    engine = ExecutionConfidenceEngine()
    return engine.score(_candidate(), _passed_validation(), root_cause_confidence=0.9)


# ── GitRuntime ─────────────────────────────────────────────────────────────────

def test_git_runtime_stages_awaiting_approval_by_default(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    runtime = GitRuntime(tmp_path)
    result = runtime.apply(
        _candidate(),
        _Finding(),
        _passed_validation(),
        _high_confidence(),
        actor="dev",
        auto_apply_enabled=False,
    )
    assert result.status == "awaiting_approval"
    assert result.remediation_id.startswith("rem.")


def test_git_runtime_forbidden_when_validation_fails(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    runtime = GitRuntime(tmp_path)
    bad = ValidationResult(patch_id="exp.e5", passed=False)
    conf = ExecutionConfidenceEngine().score(_candidate(), bad)
    result = runtime.apply(_candidate(), _Finding(), bad, conf, actor="dev")
    assert result.status == "forbidden"


def test_git_runtime_applies_when_remediation_approved(tmp_path: Path) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    from venruk.fixes.autonomous import RemediationRecord, RemediationStore

    store = RemediationStore(tmp_path)
    rid = "rem.approved1"
    store.save(
        RemediationRecord(
            remediation_id=rid,
            finding_id="f1",
            state="approved",
            attempts=1,
            fix_code="x",
            explanation="e",
            evidence_refs=["f1"],
            confidence="high",
            requires_human_review=True,
            approved_by="lead",
            rejected_by="",
            reject_reason="",
            pr_url="",
            created_at="t",
            updated_at="t",
            transitions=[],
        )
    )
    runtime = GitRuntime(tmp_path)
    result = runtime.apply(
        _candidate(),
        _Finding(),
        _passed_validation(),
        _high_confidence(),
        actor="lead",
        remediation_id=rid,
    )
    assert result.status in {"applied", "pr_created"}
    assert "SECRET_KEY" in (tmp_path / "app.py").read_text()


def test_git_apply_result_to_dict() -> None:
    assert GitApplyResult(status="awaiting_approval", remediation_id="rem.x").to_dict()[
        "status"
    ] == "awaiting_approval"


# ── Facade E5 ──────────────────────────────────────────────────────────────────

def test_facade_apply_stages_without_auto_apply_flag(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    from venruk.workspace import create_workspace

    ws = create_workspace(tmp_path, persist=False, notify_runtime=False)
    service = get_execution_service(project_root=tmp_path)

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

    monkeypatch.setattr(service._validator, "_pipeline", _StubPipeline())

    session = service.open_session(repository="acme/repo", workspace=ws)
    for state in ("analyzing", "planning", "patching", "validating"):
        session = service._sessions.transition(session, state)

    result = service.apply_patch(
        session.session_id,
        ws,
        _candidate(),
        _Finding(),
        actor="dev",
    )
    assert result["governance_passed"] is True
    assert result["apply_result"]["status"] == "awaiting_approval"
    assert result["session"]["status"] == "awaiting_approval"
    assert "execution.patch.applied" not in service.session_store.events_path.read_text()


def test_facade_apply_forbidden_when_governance_blocks(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "app.py").write_text('password = "x"\n')
    from venruk.reasoning.governance import GovernanceVerdict, ReasoningGovernance
    from venruk.workspace import create_workspace

    monkeypatch.setattr(
        ReasoningGovernance,
        "evaluate",
        lambda self, ws: GovernanceVerdict(passed=False, notes=("blocked",), blocked_count=1),
    )
    ws = create_workspace(tmp_path, persist=False, notify_runtime=False)
    service = get_execution_service(project_root=tmp_path)
    session = service.open_session(repository="acme/repo", workspace=ws)
    result = service.apply_patch(session.session_id, ws, _candidate(), _Finding())
    assert result["governance_passed"] is False
    assert result["apply_result"]["status"] == "forbidden"
