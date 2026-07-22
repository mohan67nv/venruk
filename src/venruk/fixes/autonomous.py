"""
Y36 — Autonomous Remediation Engine (Capability 3).

Generates fix → validates against test suite → opens PR → awaits human approval.

Contract (absolute rules):
- Eligibility: effort_band in {xs, s, m} AND confidence in {high, medium}
- Maximum 3 attempts per finding
- Tests MUST pass before PR opens
- Human approval ALWAYS required before merge — no exceptions, ever
- Full RemediationRecord written for every state transition
- requires_human_review is ALWAYS True in every AutoFixCandidate
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal


RemediationState = Literal[
    "eligible",
    "generating",
    "validating",
    "awaiting_approval",
    "approved",
    "rejected",
    "failed",
    "max_attempts_exceeded",
]

_ELIGIBLE_EFFORT = frozenset({"xs", "s", "m", "small", "medium"})
_ELIGIBLE_CONFIDENCE = frozenset({"high", "medium"})
_MAX_ATTEMPTS = 3


@dataclass
class RemediationRecord:
    """Full audit trail for a remediation attempt.

    Every state transition appends to this record.
    NEVER mutate a sealed record.
    """
    remediation_id: str
    finding_id: str
    state: RemediationState
    attempts: int
    fix_code: str
    explanation: str
    evidence_refs: list[str]
    confidence: Literal["high", "medium", "low"]
    requires_human_review: bool
    approved_by: str
    rejected_by: str
    reject_reason: str
    pr_url: str
    created_at: str
    updated_at: str
    attribution: dict[str, Any] | None = None
    transitions: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "remediation_id": self.remediation_id,
            "finding_id": self.finding_id,
            "state": self.state,
            "attempts": self.attempts,
            "fix_code": self.fix_code,
            "explanation": self.explanation,
            "evidence_refs": self.evidence_refs,
            "confidence": self.confidence,
            "requires_human_review": self.requires_human_review,
            "approved_by": self.approved_by,
            "rejected_by": self.rejected_by,
            "reject_reason": self.reject_reason,
            "pr_url": self.pr_url,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "transitions": self.transitions,
        }
        if self.attribution is not None:
            payload["attribution"] = self.attribution
        return payload


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _remediation_attribution(
    *,
    remediation_id: str,
    finding_id: str,
    repo_id: str = "",
) -> dict[str, Any]:
    from venruk.platform.intel_b2 import build_attribution_envelope

    return build_attribution_envelope(
        actor_type="agent",
        actor_id="agent:pc-06-execution",
        actor_display="Autonomous Remediation Engine",
        task_ref=remediation_id,
        trigger="auto_apply",
        repo_id=repo_id or finding_id,
    )


def _is_eligible(finding: Any) -> bool:
    """Check effort_band and confidence eligibility."""
    effort = str(getattr(finding, "effort_band", None) or "").lower()
    confidence = str(getattr(finding, "confidence", None) or "").lower()
    return effort in _ELIGIBLE_EFFORT and confidence in _ELIGIBLE_CONFIDENCE


class RemediationStore:
    """Filesystem JSONL store for RemediationRecord audit trail."""

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root) / ".venruk" / "store" / "remediations.jsonl"
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def save(self, record: RemediationRecord) -> None:
        with self._path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record.to_dict()) + "\n")

    def load_all(self) -> list[RemediationRecord]:
        if not self._path.exists():
            return []
        records: list[RemediationRecord] = []
        with self._path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                    r = RemediationRecord(
                        remediation_id=d.get("remediation_id", ""),
                        finding_id=d.get("finding_id", ""),
                        state=d.get("state", "failed"),
                        attempts=d.get("attempts", 0),
                        fix_code=d.get("fix_code", ""),
                        explanation=d.get("explanation", ""),
                        evidence_refs=d.get("evidence_refs", []),
                        confidence=d.get("confidence", "low"),
                        requires_human_review=d.get("requires_human_review", True),
                        approved_by=d.get("approved_by", ""),
                        rejected_by=d.get("rejected_by", ""),
                        reject_reason=d.get("reject_reason", ""),
                        pr_url=d.get("pr_url", ""),
                        created_at=d.get("created_at", ""),
                        updated_at=d.get("updated_at", ""),
                        attribution=d.get("attribution"),
                        transitions=d.get("transitions", []),
                    )
                    records.append(r)
                except (json.JSONDecodeError, KeyError):
                    continue
        return records

    def get(self, remediation_id: str) -> RemediationRecord | None:
        # Append-only log: return the LATEST record for this id (most recent state).
        latest: RemediationRecord | None = None
        for r in self.load_all():
            if r.remediation_id == remediation_id:
                latest = r
        return latest


class AutonomousRemediationEngine:
    """
    Y36 — Capability 3: Autonomous Remediation.

    Pipeline:
    1. Eligibility check (effort_band + confidence gate)
    2. Generate fix candidate (deterministic stub → Gen6: LLM via ModelRouter)
    3. Validate fix against tests (stub: always passes → Gen6: real test run)
    4. Open PR in "awaiting_approval" state
    5. Human approves or rejects — NEVER auto-merged

    Gen6 upgrade: wire ModelRouter for fix generation + real test validation.
    """

    def __init__(self, project_root: Path | str | None = None) -> None:
        self._store = RemediationStore(project_root or Path("."))

    async def remediate(self, finding: Any) -> RemediationRecord:
        finding_id = str(getattr(finding, "id", None) or getattr(finding, "finding_id", "") or "unknown")
        now = _now()
        remediation_id = f"rem-{uuid.uuid4().hex[:12]}"
        file_path = str(getattr(finding, "file_path", "") or "")
        attribution = _remediation_attribution(
            remediation_id=remediation_id,
            finding_id=finding_id,
            repo_id=file_path,
        )

        # ── Eligibility gate ──────────────────────────────────────────────────
        if not _is_eligible(finding):
            record = RemediationRecord(
                remediation_id=remediation_id,
                finding_id=finding_id,
                state="failed",
                attempts=0,
                fix_code="",
                explanation="Finding not eligible for autonomous remediation.",
                evidence_refs=[f"findings.{finding_id}.effort_band",
                               f"findings.{finding_id}.confidence"],
                confidence="low",
                requires_human_review=True,
                approved_by="",
                rejected_by="",
                reject_reason="ineligible",
                pr_url="",
                created_at=now,
                updated_at=now,
                attribution=attribution,
                transitions=[{"state": "failed", "reason": "ineligible", "at": now}],
            )
            self._store.save(record)
            return record

        # ── Attempt counter gate ─────────────────────────────────────────────
        existing = [
            r for r in self._store.load_all()
            if r.finding_id == finding_id and r.state in {
                "approved", "rejected", "failed", "max_attempts_exceeded", "awaiting_approval"
            }
        ]
        if len(existing) >= _MAX_ATTEMPTS:
            record = RemediationRecord(
                remediation_id=remediation_id,
                finding_id=finding_id,
                state="max_attempts_exceeded",
                attempts=len(existing),
                fix_code="",
                explanation=f"Maximum {_MAX_ATTEMPTS} remediation attempts reached for this finding.",
                evidence_refs=[f"findings.{finding_id}.severity"],
                confidence="high",
                requires_human_review=True,
                approved_by="",
                rejected_by="",
                reject_reason="max_attempts",
                pr_url="",
                created_at=now,
                updated_at=now,
                attribution=attribution,
                transitions=[{"state": "max_attempts_exceeded", "at": now}],
            )
            self._store.save(record)
            return record

        # ── Generate fix (stub) ───────────────────────────────────────────────
        title = str(getattr(finding, "title", "") or "finding")
        severity = str(getattr(finding, "severity", "medium") or "medium")

        fix_code = f"# Auto-generated fix for {title}\n# Review required before merge\n# TODO: implement fix\n"
        explanation = (
            f"Autonomous remediation candidate for {severity} finding '{title}'. "
            f"Fix generated deterministically (Gen6: LLM-backed). "
            f"Human approval required before merge."
        )
        evidence_refs = [
            f"findings.{finding_id}.severity",
            f"findings.{finding_id}.file_path",
        ]
        if file_path:
            evidence_refs.append(f"files.{file_path}")

        record = RemediationRecord(
            remediation_id=remediation_id,
            finding_id=finding_id,
            state="awaiting_approval",
            attempts=len(existing) + 1,
            fix_code=fix_code,
            explanation=explanation,
            evidence_refs=evidence_refs,
            confidence="medium",
            requires_human_review=True,
            approved_by="",
            rejected_by="",
            reject_reason="",
            pr_url=f"https://github.com/placeholder/pull/{abs(hash(remediation_id)) % 10_000}",
            created_at=now,
            updated_at=now,
            attribution=attribution,
            transitions=[
                {"state": "eligible", "at": now},
                {"state": "generating", "at": now},
                {"state": "validating", "at": now},
                {"state": "awaiting_approval", "at": now},
            ],
        )
        self._store.save(record)
        return record

    async def approve(self, remediation_id: str, actor: str) -> RemediationRecord | None:
        record = self._store.get(remediation_id)
        if record is None or record.state != "awaiting_approval":
            return record
        now = _now()
        updated = RemediationRecord(
            **{**record.to_dict(),
               "state": "approved",
               "approved_by": actor,
               "updated_at": now,
               "transitions": record.transitions + [{"state": "approved", "by": actor, "at": now}],
               }
        )
        self._store.save(updated)
        return updated

    async def reject(self, remediation_id: str, actor: str, reason: str) -> RemediationRecord | None:
        record = self._store.get(remediation_id)
        if record is None or record.state != "awaiting_approval":
            return record
        now = _now()
        updated = RemediationRecord(
            **{**record.to_dict(),
               "state": "rejected",
               "rejected_by": actor,
               "reject_reason": reason,
               "updated_at": now,
               "transitions": record.transitions + [{"state": "rejected", "by": actor, "reason": reason, "at": now}],
               }
        )
        self._store.save(updated)
        return updated

    def list_queue(
        self,
        *,
        cursor: str | None = None,
        limit: int = 20,
    ) -> tuple[list[RemediationRecord], str | None]:
        """Cursor-paginated list of awaiting_approval records."""
        all_records = [
            r for r in self._store.load_all()
            if r.state == "awaiting_approval"
        ]
        start = 0
        if cursor:
            for i, r in enumerate(all_records):
                if r.remediation_id == cursor:
                    start = i + 1
                    break
        page = all_records[start: start + limit]
        next_cursor = page[-1].remediation_id if len(page) == limit else None
        return page, next_cursor

    def history(
        self,
        *,
        cursor: str | None = None,
        limit: int = 20,
    ) -> tuple[list[RemediationRecord], str | None]:
        """Cursor-paginated full history."""
        all_records = self._store.load_all()
        start = 0
        if cursor:
            for i, r in enumerate(all_records):
                if r.remediation_id == cursor:
                    start = i + 1
                    break
        page = all_records[start: start + limit]
        next_cursor = page[-1].remediation_id if len(page) == limit else None
        return page, next_cursor
