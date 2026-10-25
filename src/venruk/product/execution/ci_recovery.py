"""CI Recovery Runtime (E7) — CI-failure to repair loop.

Consumes ``cli.commands.ci`` gate semantics (``_gate_blocking_findings``) and
the RemediationStore attempts ledger (max 3 per finding, program section 7.11).

On CI gate failure while a session is in ``ci_watch``, loops back to patch
generation once per attempt until the gate passes or attempts are exhausted.

Feature flag: ``product.execution.ci_recovery`` (default OFF, Strategy Phase 3).
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from venruk.fixes.autonomous import RemediationStore

MAX_CI_RECOVERY_ATTEMPTS = 3


@dataclass(frozen=True)
class CiGateStatus:
    """PR gate evaluation using the same rules as ``venruk review-pr``."""

    passed: bool
    blocking_critical: int = 0
    blocking_high: int = 0
    blocking_finding_ids: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "blocking_critical": self.blocking_critical,
            "blocking_high": self.blocking_high,
            "blocking_finding_ids": list(self.blocking_finding_ids),
        }


@dataclass(frozen=True)
class CiRecoveryResult:
    """Outcome of one CI recovery evaluation or retry."""

    status: str  # not_needed | retry | recovered | max_attempts_exceeded | disabled
    attempt_n: int = 0
    gate: CiGateStatus = field(default_factory=lambda: CiGateStatus(passed=True))
    finding_id: str = ""
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "attempt_n": self.attempt_n,
            "gate": self.gate.to_dict(),
            "finding_id": self.finding_id,
            "message": self.message,
        }


class CiRecoveryRuntime:
    """CI-failure repair loop (ENG-0702 workflow seam, program section 7.11)."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()

    def evaluate_gate(self, scan_result: Any) -> CiGateStatus:
        """Mirror ``review-pr`` blocking semantics."""
        from venruk.cli.commands.ci import _gate_blocking_findings
        from venruk.core.models import Severity

        critical = _gate_blocking_findings(scan_result, severity=Severity.CRITICAL)
        high = _gate_blocking_findings(scan_result, severity=Severity.HIGH)
        blocking = critical + high
        ids = tuple(
            str(getattr(f, "id", None) or getattr(f, "finding_id", ""))
            for f in blocking
            if getattr(f, "id", None) or getattr(f, "finding_id", None)
        )
        return CiGateStatus(
            passed=len(blocking) == 0,
            blocking_critical=len(critical),
            blocking_high=len(high),
            blocking_finding_ids=ids,
        )

    def count_attempts(self, finding_id: str) -> int:
        """Attempts ledger — RemediationStore is the sole source (section 10.3)."""
        if not finding_id:
            return 0
        store = RemediationStore(self._root)
        return len(
            [
                r
                for r in store.load_all()
                if r.finding_id == finding_id
                and r.state
                in {
                    "awaiting_approval",
                    "approved",
                    "rejected",
                    "failed",
                    "max_attempts_exceeded",
                }
            ]
        )

    def recover(
        self,
        session_id: str,
        scan_result: Any,
        *,
        retry_callback: Callable[[str, int], None] | None = None,
        ci_recovery_enabled: bool = True,
    ) -> CiRecoveryResult:
        """Evaluate CI gate and optionally trigger one repair retry."""
        if not ci_recovery_enabled:
            return CiRecoveryResult(
                status="disabled",
                message="product.execution.ci_recovery is disabled",
            )

        gate = self.evaluate_gate(scan_result)
        if gate.passed:
            return CiRecoveryResult(
                status="recovered",
                gate=gate,
                message="CI gate passed",
            )

        finding_id = gate.blocking_finding_ids[0] if gate.blocking_finding_ids else ""
        attempts = self.count_attempts(finding_id)
        if attempts >= MAX_CI_RECOVERY_ATTEMPTS:
            return CiRecoveryResult(
                status="max_attempts_exceeded",
                attempt_n=attempts,
                gate=gate,
                finding_id=finding_id,
                message=f"Maximum {MAX_CI_RECOVERY_ATTEMPTS} recovery attempts reached",
            )

        attempt_n = attempts + 1
        if retry_callback is not None:
            retry_callback(session_id, attempt_n)

        return CiRecoveryResult(
            status="retry",
            attempt_n=attempt_n,
            gate=gate,
            finding_id=finding_id,
            message="CI gate failed; patch regeneration triggered",
        )

    def run_scan(self) -> Any:
        """Quick scan for gate evaluation (same mode as review-pr)."""
        from venruk.app.scan_service import ScanService
        from venruk.core.models import ScanMode

        return ScanService(root_path=self._root).scan(
            scan_mode=ScanMode.QUICK, persist=False
        )
