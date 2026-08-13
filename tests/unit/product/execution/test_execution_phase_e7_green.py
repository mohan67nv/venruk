"""EEP Phase E7 gate — CI recovery loop (product.execution.ci_recovery)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import pytest

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from venruk.product.execution import (
    CiRecoveryRuntime,
    get_execution_service,
    reset_execution_service,
)
from venruk.product.execution.ci_recovery import CiGateStatus, CiRecoveryResult

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_execution_service()
    yield
    reset_execution_service()


@dataclass
class _ScanResult:
    findings: list[Any] = field(default_factory=list)


def _critical_finding(fid: str = "SEC-001") -> Finding:
    return Finding(
        id=fid,
        title="Critical issue",
        description="test",
        severity=Severity.CRITICAL,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="app.py", start_line=1, end_line=1),
        rule_id=fid,
        scanner="sast",
    )


def test_gate_passes_with_no_blocking_findings() -> None:
    runtime = CiRecoveryRuntime(".")
    gate = runtime.evaluate_gate(_ScanResult(findings=[]))
    assert gate.passed is True
    assert gate.blocking_critical == 0


def test_gate_fails_on_critical_findings() -> None:
    runtime = CiRecoveryRuntime(".")
    gate = runtime.evaluate_gate(
        _ScanResult(findings=[_critical_finding()])
    )
    assert gate.passed is False
    assert gate.blocking_critical == 1
    assert gate.blocking_finding_ids == ("SEC-001",)


def test_recovery_disabled_when_flag_off() -> None:
    runtime = CiRecoveryRuntime(".")
    result = runtime.recover("s1", _ScanResult(), ci_recovery_enabled=False)
    assert result.status == "disabled"


def test_recovery_retries_when_gate_fails(tmp_path: Path) -> None:
    runtime = CiRecoveryRuntime(tmp_path)
    attempts: list[int] = []

    def _cb(sid: str, n: int) -> None:
        attempts.append(n)

    result = runtime.recover(
        "s1",
        _ScanResult(findings=[_critical_finding()]),
        retry_callback=_cb,
        ci_recovery_enabled=True,
    )
    assert result.status == "retry"
    assert result.attempt_n == 1
    assert attempts == [1]


def test_recovery_max_attempts_exceeded(tmp_path: Path) -> None:
    from venruk.fixes.autonomous import RemediationRecord, RemediationStore

    store = RemediationStore(tmp_path)
    for i in range(3):
        store.save(
            RemediationRecord(
                remediation_id=f"rem.{i}",
                finding_id="SEC-001",
                state="awaiting_approval",
                attempts=i + 1,
                fix_code="",
                explanation="",
                evidence_refs=[],
                confidence="medium",
                requires_human_review=True,
                approved_by="",
                rejected_by="",
                reject_reason="",
                pr_url="",
                created_at="t",
                updated_at="t",
                transitions=[],
            )
        )

    runtime = CiRecoveryRuntime(tmp_path)
    result = runtime.recover(
        "s1",
        _ScanResult(findings=[_critical_finding()]),
        ci_recovery_enabled=True,
    )
    assert result.status == "max_attempts_exceeded"
    assert result.attempt_n == 3


def test_facade_recover_ci_emits_event(tmp_path: Path, monkeypatch) -> None:
    from venruk.workspace import create_workspace

    monkeypatch.setenv("VENRUK_PRODUCT_EXECUTION_CI_RECOVERY", "true")

    class _StubRecovery:
        def run_scan(self) -> Any:
            return _ScanResult(findings=[_critical_finding()])

        def recover(self, session_id, scan_result, **kwargs) -> CiRecoveryResult:
            cb = kwargs.get("retry_callback")
            if cb:
                cb(session_id, 1)
            return CiRecoveryResult(
                status="retry",
                attempt_n=1,
                gate=CiGateStatus(passed=False, blocking_critical=1),
                finding_id="SEC-001",
            )

    ws = create_workspace(tmp_path, persist=False, notify_runtime=False)
    service = get_execution_service(project_root=tmp_path)
    monkeypatch.setattr(service, "_ci_recovery", _StubRecovery())

    session = service.open_session(repository="acme/repo", workspace=ws)
    for state in ("analyzing", "planning", "patching", "validating", "applying", "ci_watch"):
        session = service._sessions.transition(session, state)

    result = service.recover_ci(session.session_id, ws)
    assert result["recovery"]["status"] == "retry"
    assert "execution.ci.recovery_attempted" in service.session_store.events_path.read_text()
