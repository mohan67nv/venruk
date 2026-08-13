"""Git Runtime (E5) — branch/commit/push/PR operations.

REUSES (program section 10.4 — the ONLY Git write paths):
  * ``fixes.github_pr.create_pull_request`` — remote PR creation
  * ``core.git`` — repo metadata (branch, commit, repo name)
  * ``fixes.autonomous.RemediationStore`` — approval/attempts ledger (sole ledger)

E5 (Assisted Fixes): validated candidates are staged in ``awaiting_approval``
via RemediationStore; local file writes and PR opens happen only after explicit
human approval (or when ``product.execution.auto_apply`` is enabled AND
confidence recommends auto_apply — E6 path, gated here).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.product.execution.models import (
    ConfidenceScore,
    PatchCandidate,
    ValidationResult,
)
from venruk.product.execution.validation import _apply_unified_diff


@dataclass(frozen=True)
class GitApplyResult:
    """Outcome of a Git Runtime apply attempt."""

    status: str  # awaiting_approval | auto_applied | pr_created | applied | forbidden | failed
    branch: str = ""
    pr_url: str = ""
    remediation_id: str = ""
    error: str = ""

    def to_dict(self) -> dict[str, str]:
        payload: dict[str, str] = {
            "status": self.status,
            "branch": self.branch,
            "pr_url": self.pr_url,
            "remediation_id": self.remediation_id,
        }
        if self.error:
            payload["error"] = self.error
        return payload


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _confidence_band(score: ConfidenceScore) -> str:
    if score.overall >= 0.9:
        return "high"
    if score.overall >= 0.6:
        return "medium"
    return "low"


class GitRuntime:
    """Policy-gated Git operations for execution patch candidates."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()

    def apply(
        self,
        candidate: PatchCandidate,
        finding: Any,
        validation: ValidationResult,
        confidence: ConfidenceScore,
        *,
        actor: str,
        auto_apply_enabled: bool = False,
        remediation_id: str | None = None,
    ) -> GitApplyResult:
        """Apply policy gates then stage or execute the patch (program 7.10)."""
        if not validation.passed:
            return GitApplyResult(
                status="forbidden",
                error="Validation must pass before apply",
            )
        if confidence.recommended_action == "discard":
            return GitApplyResult(
                status="forbidden",
                error="Confidence below review threshold",
            )

        patched = self._patched_content(candidate, finding)
        if patched is None:
            return GitApplyResult(status="failed", error="Could not apply patch diff")

        # E6 auto-apply path — only when flag ON and confidence says so.
        if auto_apply_enabled and confidence.recommended_action == "auto_apply":
            rid = self._record_auto_apply_audit(
                candidate, finding, patched, confidence, actor
            )
            result = self._execute_apply(
                candidate, finding, patched, validation, actor, remediation_id=rid
            )
            if result.status in ("applied", "pr_created"):
                return GitApplyResult(
                    status="auto_applied",
                    branch=result.branch,
                    pr_url=result.pr_url,
                    remediation_id=rid,
                )
            return result

        # Approved remediation replay (human approved via RemediationStore).
        if remediation_id:
            return self._apply_approved_remediation(
                remediation_id, candidate, finding, patched, validation, actor
            )

        # E5 assisted default: stage for human approval, never auto-write.
        return self._stage_awaiting_approval(
            candidate, finding, patched, confidence, actor
        )

    def _record_auto_apply_audit(
        self,
        candidate: PatchCandidate,
        finding: Any,
        patched: str,
        confidence: ConfidenceScore,
        actor: str,
    ) -> str:
        """E6 audit trail — auto-approved remediation in RemediationStore."""
        from venruk.fixes.autonomous import RemediationRecord, RemediationStore

        finding_id = str(getattr(finding, "id", None) or getattr(finding, "finding_id", ""))
        rid = f"rem.auto.{uuid.uuid4().hex[:10]}"
        now = _now()
        record = RemediationRecord(
            remediation_id=rid,
            finding_id=finding_id,
            state="approved",
            attempts=1,
            fix_code=patched,
            explanation=(
                f"E6 trusted auto-apply for patch {candidate.patch_id} "
                f"(confidence={confidence.overall}, actor={actor})"
            ),
            evidence_refs=[candidate.patch_id, "policy:auto_apply"],
            confidence="high",
            requires_human_review=False,
            approved_by="system:auto_apply",
            rejected_by="",
            reject_reason="",
            pr_url="",
            created_at=now,
            updated_at=now,
            transitions=[
                {"to": "auto_approved", "at": now, "actor": "system:auto_apply"},
                {"to": "approved", "at": now, "actor": "system:auto_apply"},
            ],
        )
        RemediationStore(self._root).save(record)
        return rid

    def _stage_awaiting_approval(
        self,
        candidate: PatchCandidate,
        finding: Any,
        patched: str,
        confidence: ConfidenceScore,
        actor: str,
    ) -> GitApplyResult:
        from venruk.fixes.autonomous import RemediationRecord, RemediationStore

        finding_id = str(getattr(finding, "id", None) or getattr(finding, "finding_id", ""))
        rid = f"rem.{uuid.uuid4().hex[:12]}"
        now = _now()
        record = RemediationRecord(
            remediation_id=rid,
            finding_id=finding_id,
            state="awaiting_approval",
            attempts=1,
            fix_code=patched,
            explanation=f"EEP patch {candidate.patch_id} awaiting approval (actor={actor})",
            evidence_refs=[candidate.patch_id, f"confidence={confidence.overall}"],
            confidence=_confidence_band(confidence),  # type: ignore[arg-type]
            requires_human_review=True,
            approved_by="",
            rejected_by="",
            reject_reason="",
            pr_url="",
            created_at=now,
            updated_at=now,
            transitions=[{"to": "awaiting_approval", "at": now, "actor": actor}],
        )
        RemediationStore(self._root).save(record)
        return GitApplyResult(
            status="awaiting_approval",
            remediation_id=rid,
        )

    def _apply_approved_remediation(
        self,
        remediation_id: str,
        candidate: PatchCandidate,
        finding: Any,
        patched: str,
        validation: ValidationResult,
        actor: str,
    ) -> GitApplyResult:
        from venruk.fixes.autonomous import RemediationStore

        record = RemediationStore(self._root).get(remediation_id)
        if record is None:
            return GitApplyResult(
                status="failed",
                remediation_id=remediation_id,
                error="Unknown remediation_id",
            )
        if record.state != "approved":
            return GitApplyResult(
                status="awaiting_approval",
                remediation_id=remediation_id,
                error=f"Remediation is '{record.state}', not approved",
            )
        return self._execute_apply(
            candidate, finding, patched, validation, actor, remediation_id=remediation_id
        )

    def _execute_apply(
        self,
        candidate: PatchCandidate,
        finding: Any,
        patched: str,
        validation: ValidationResult,
        actor: str,
        *,
        remediation_id: str = "",
    ) -> GitApplyResult:
        location = getattr(finding, "location", None)
        file_path = str(getattr(location, "file_path", "") or "")
        target = self._root / file_path if file_path else None
        branch = ""

        if target is not None and target.parent.exists():
            backup = target.with_suffix(target.suffix + ".venruk.bak")
            try:
                if target.exists():
                    backup.write_text(target.read_text(encoding="utf-8"), encoding="utf-8")
                target.write_text(patched, encoding="utf-8")
            except OSError as exc:
                return GitApplyResult(
                    status="failed",
                    remediation_id=remediation_id,
                    error=str(exc),
                )

        pr_url = self._open_pr(finding, patched, validation)
        if pr_url:
            return GitApplyResult(
                status="pr_created",
                branch=branch,
                pr_url=pr_url,
                remediation_id=remediation_id,
            )
        return GitApplyResult(
            status="applied",
            branch=branch,
            remediation_id=remediation_id,
        )

    def _open_pr(
        self, finding: Any, patched: str, validation: ValidationResult
    ) -> str:
        try:
            from venruk.core.git import get_repo_name
            from venruk.fixes.github_pr import create_pull_request
            from venruk.intelligence.fix_validation import FixValidationResult

            repo_name = get_repo_name(self._root) or self._root.name
            fix_result = FixValidationResult(
                level1_pass=validation.compile,
                level2_pass=validation.tests,
                level3_pass=validation.security,
                level4_pass=validation.regression,
                confidence_score=int(validation.passed) * 100,
            )
            url = create_pull_request(
                finding, fix_result, patched, repo_name=repo_name
            )
            return url or ""
        except Exception:
            return ""

    def _patched_content(self, candidate: PatchCandidate, finding: Any) -> str | None:
        location = getattr(finding, "location", None)
        file_path = str(getattr(location, "file_path", "") or "")
        if not file_path:
            return None
        target = self._root / file_path
        if not target.exists():
            return None
        try:
            original = target.read_text(encoding="utf-8")
        except OSError:
            return None
        return _apply_unified_diff(original, candidate.diff)
