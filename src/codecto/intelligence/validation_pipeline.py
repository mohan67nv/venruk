"""
Validation Pipeline Foundation — Phase F2.

A deterministic, read-only verification layer that closes the CodeCTO
intelligence loop by answering: "Has this finding been fixed?  How
effectively?"

  Finding → Reachability → Risk → Ownership → Copilot → Fix Agent → **Validation**

Design principles
-----------------
1. **No AI calls.**  All status decisions are rule-based comparisons of
   finding identity, severity, and fingerprint.
2. **No code modifications.**  Strictly read-only.
3. **No PR creation.**  This is a *verification* layer, not a *remediation* one.
4. **Deterministic.**  Same baseline + current inputs → identical results,
   independent of iteration order.  All output collections are sorted by
   stable keys before storage in tuples.
5. **Fully serialisable.**  Every model supports ``to_dict()`` / ``from_dict()``
   with a stable, versioned schema.
6. **Graceful degradation.**  ``baseline_risk_report``, ``current_risk_report``,
   ``baseline_attack_paths``, and ``current_attack_paths`` are all optional.

Verification rules
------------------
The pipeline compares each baseline finding against the current scan state:

  **VERIFIED_FIXED**
      The finding is not present in the current findings either by exact
      ``finding_id`` or by ``fingerprint``.  The vulnerability is gone.

  **PARTIALLY_FIXED**
      The finding is present in the current findings (by ``finding_id`` or
      ``fingerprint``) but its severity was *reduced* compared to baseline.
      Progress was made but the risk is not fully eliminated.

  **STILL_PRESENT**
      The finding is present in the current findings with the same or higher
      severity.  No effective remediation occurred.

  **UNVERIFIABLE**
      The ``finding_id`` is not present in the baseline — we have no
      prior-state record, so we cannot determine whether a change occurred.

  **REGRESSION**
      A ``finding_id`` that is absent from the *baseline* but present in
      the *current* scan, and whose fingerprint matches a baseline finding
      that was previously verified as fixed in the same pipeline run.  This
      signals that a previously-fixed issue has re-emerged.

Fingerprint matching
--------------------
When an exact ``finding_id`` lookup fails, the pipeline attempts a secondary
lookup by ``Finding.fingerprint`` (content hash of
``rule_id:file_path:start_line``).  This handles the common case where a
finding is re-emitted with a different ID after a code refactor while the
underlying vulnerability remains.

Risk score proxy
----------------
Per-finding risk is represented by ``RiskRecord.severity_weight`` from the
``RiskAttributionReport`` when available, falling back to
``Finding.severity.weight``.  ``risk_reduced_total`` in
``ValidationSummary`` accumulates the sum of ``max(0, before - after)``
over all findings where both scores are available.

Models
------
  ``ValidationStatus``    — VERIFIED_FIXED | PARTIALLY_FIXED | STILL_PRESENT
                            | UNVERIFIABLE | REGRESSION
  ``ValidationArtifact``  — lean point-in-time finding snapshot
  ``ValidationResult``    — per-finding comparison outcome with evidence
  ``ValidationSummary``   — aggregate statistics across all results
  ``ValidationReport``    — full report (results tuple + summary)

Pipeline
--------
  ``ValidationPipeline``

      ``validate_finding(finding_id)``
          Validate a single baseline finding against the current state.

      ``validate_fix_candidate(candidate)``
          Validate the finding addressed by a ``FixCandidate``.

      ``validate_fix_plan(plan)``
          Validate all candidates in a ``FixPlan``; returns a
          ``ValidationReport`` scoped to the plan.

      ``validate_all()``
          Validate every baseline finding; returns the full
          ``ValidationReport``.

IDs (deterministic)
--------------------
  result_id  = sha256("vr:<finding_id>")[:12]
  report_id  = sha256("report:<scope>")[:12]
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Any

from codecto.intelligence.analysis_provenance import (
    AnalysisEvidence,
    EvidenceKind,
    EvidenceRef,
)

if TYPE_CHECKING:
    from codecto.core.models import Finding
    from codecto.intelligence.fix_agent import FixCandidate, FixPlan
    from codecto.intelligence.reachability_models import AttackPath
    from codecto.intelligence.risk_attribution_models import (
        RiskAttributionReport,
        RiskRecord,
    )


# ── Constants ─────────────────────────────────────────────────────────────────

_ARTIFACT_VERSION = "validation_artifact.v1"
_RESULT_VERSION = "validation_result.v1"
_SUMMARY_VERSION = "validation_summary.v1"
_REPORT_VERSION = "validation_report.v1"
_PRODUCER = "validation_pipeline.v1"


# ── Internal helpers ───────────────────────────────────────────────────────────

def _sha256_prefix(text: str, length: int = 12) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:length]


def _result_id(finding_id: str) -> str:
    return _sha256_prefix(f"vr:{finding_id}")


def _report_id(scope: str) -> str:
    return _sha256_prefix(f"report:{scope}")


def _artifact_from_finding(finding: Finding) -> ValidationArtifact:
    """Create a lean ``ValidationArtifact`` snapshot from a ``Finding``."""
    return ValidationArtifact(
        finding_id=finding.id,
        severity=finding.severity.value,
        severity_weight=finding.severity.weight,
        category=finding.category.value,
        rule_id=finding.rule_id,
        file_path=finding.location.file_path if finding.location else None,
        start_line=finding.location.start_line if finding.location else None,
        fingerprint=finding.fingerprint,
        owner=finding.owner or "Unknown",
    )


def _risk_score_for(
    report: RiskAttributionReport | None,
    finding_id: str,
    fallback: float,
) -> float:
    """Look up per-finding severity_weight from a RiskAttributionReport."""
    if report is not None:
        for record in report.records:
            if record.finding_id == finding_id:
                return record.severity_weight
    return fallback


def _ap_count_for(
    attack_paths: list[AttackPath] | None,
    finding_id: str,
) -> int:
    if not attack_paths:
        return 0
    return sum(1 for ap in attack_paths if ap.finding_id == finding_id)


def _determine_status(
    baseline: Finding,
    current_by_id: Finding | None,
    current_by_fp: Finding | None,
) -> tuple[ValidationStatus, str]:
    """
    Core rule engine.  Returns ``(status, reason)`` given lookup results.

    Lookup precedence:
      1. Exact ``finding_id`` match in current findings.
      2. Fingerprint match in current findings (same vulnerability, new ID).
      3. Neither found → VERIFIED_FIXED.
    """
    matched = current_by_id if current_by_id is not None else current_by_fp

    if matched is None:
        return (
            ValidationStatus.VERIFIED_FIXED,
            "Finding is no longer present in the current scan.",
        )

    baseline_weight = baseline.severity.weight
    current_weight = matched.severity.weight

    fp_suffix = " (matched by fingerprint)" if current_by_id is None else ""

    if current_weight < baseline_weight:
        return (
            ValidationStatus.PARTIALLY_FIXED,
            (
                f"Severity reduced from {baseline.severity.value} to "
                f"{matched.severity.value}{fp_suffix}."
            ),
        )

    return (
        ValidationStatus.STILL_PRESENT,
        (
            f"Finding still present with {matched.severity.value} severity"
            f"{fp_suffix}."
        ),
    )


def _build_summary(results: list[ValidationResult]) -> ValidationSummary:
    """Compute ``ValidationSummary`` from a list of results."""
    counts = {s: 0 for s in ValidationStatus}
    for r in results:
        counts[r.status] += 1

    # Risk reduction: sum max(0, before − after) for findings with both scores.
    risk_reduced = 0.0
    for r in results:
        if r.risk_score_before is not None:
            after = r.risk_score_after if r.risk_score_after is not None else 0.0
            risk_reduced += max(0.0, r.risk_score_before - after)

    total = len(results)
    effective = counts[ValidationStatus.VERIFIED_FIXED] + counts[ValidationStatus.PARTIALLY_FIXED]
    eff_pct = round(effective / total * 100.0, 2) if total > 0 else 0.0

    return ValidationSummary(
        total_validated=total,
        verified_fixed=counts[ValidationStatus.VERIFIED_FIXED],
        partially_fixed=counts[ValidationStatus.PARTIALLY_FIXED],
        still_present=counts[ValidationStatus.STILL_PRESENT],
        unverifiable=counts[ValidationStatus.UNVERIFIABLE],
        regression_count=counts[ValidationStatus.REGRESSION],
        risk_reduced_total=round(risk_reduced, 4),
        fix_effectiveness_pct=eff_pct,
    )


# ══════════════════════════════════════════════════════════════════════════════
# Models
# ══════════════════════════════════════════════════════════════════════════════

class ValidationStatus(str, Enum):
    """
    Outcome of validating a single finding against the current scan state.

    Values are ordered by remediation quality:
    ``VERIFIED_FIXED`` (best) → ``REGRESSION`` (worst for security posture).
    """

    VERIFIED_FIXED = "verified_fixed"
    """
    The finding is gone from the current scan.  No matching ``finding_id``
    and no matching ``fingerprint`` found.  The vulnerability is eliminated.
    """

    PARTIALLY_FIXED = "partially_fixed"
    """
    The finding still exists but its severity was *reduced* compared to
    baseline.  Partial remediation occurred; residual risk remains.
    """

    STILL_PRESENT = "still_present"
    """
    The finding is present in the current scan with the same or higher
    severity.  No effective remediation was observed.
    """

    UNVERIFIABLE = "unverifiable"
    """
    The ``finding_id`` is absent from the baseline.  Without a prior-state
    record the pipeline cannot determine whether a change occurred.
    """

    REGRESSION = "regression"
    """
    A finding that was absent from the baseline has reappeared in the current
    scan and its fingerprint matches a baseline finding that was fixed in this
    pipeline run.  A previously remediated vulnerability has re-emerged.
    """

    @property
    def is_positive(self) -> bool:
        """``True`` if the status represents full or partial remediation."""
        return self in (ValidationStatus.VERIFIED_FIXED, ValidationStatus.PARTIALLY_FIXED)

    @property
    def order(self) -> int:
        """Numeric rank: 1 (best) to 5 (worst)."""
        return {
            "verified_fixed": 1,
            "partially_fixed": 2,
            "still_present": 3,
            "unverifiable": 4,
            "regression": 5,
        }[self.value]


# ── ValidationArtifact ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ValidationArtifact:
    """
    A lean, JSON-serialisable point-in-time snapshot of a finding.

    Used to record both the *baseline* state and the *current* state of a
    finding so that ``ValidationResult`` carries enough context to explain
    the comparison without requiring the original ``Finding`` object.
    """

    finding_id: str
    """Canonical finding ID at the time this snapshot was taken."""

    severity: str
    """Severity string (e.g. ``"critical"``, ``"high"``)."""

    severity_weight: float
    """Numeric severity weight for scoring (e.g. 15.0 for CRITICAL)."""

    category: str
    """Finding category value string (e.g. ``"security"``)."""

    rule_id: str
    """Rule that triggered this finding."""

    file_path: str | None
    """Source file path, if available."""

    start_line: int | None
    """Source line, if available."""

    fingerprint: str | None
    """Content fingerprint (sha256 prefix of rule_id:file_path:line)."""

    owner: str
    """Resolved owner (``"Unknown"`` if unset)."""

    schema_version: str = _ARTIFACT_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "finding_id": self.finding_id,
            "severity": self.severity,
            "severity_weight": self.severity_weight,
            "category": self.category,
            "rule_id": self.rule_id,
            "file_path": self.file_path,
            "start_line": self.start_line,
            "fingerprint": self.fingerprint,
            "owner": self.owner,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ValidationArtifact:
        return cls(
            schema_version=data.get("schema_version", _ARTIFACT_VERSION),
            finding_id=data["finding_id"],
            severity=data["severity"],
            severity_weight=float(data["severity_weight"]),
            category=data["category"],
            rule_id=data["rule_id"],
            file_path=data.get("file_path"),
            start_line=data.get("start_line"),
            fingerprint=data.get("fingerprint"),
            owner=data.get("owner", "Unknown"),
        )


# ── ValidationResult ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ValidationResult:
    """
    Outcome of validating a single baseline finding against the current scan.

    Immutable once created.  Carries lean snapshots of both the baseline and
    current finding state (``ValidationArtifact``) so it is fully
    self-contained for reporting.

    Risk scores (``risk_score_before``, ``risk_score_after``) use
    ``RiskRecord.severity_weight`` from the supplied risk reports when
    available, falling back to ``Finding.severity.weight``.  For
    ``VERIFIED_FIXED`` findings, ``risk_score_after`` is always ``0.0``
    (the finding no longer contributes risk).
    """

    result_id: str
    """Deterministic ID: sha256("vr:<finding_id>")[:12]."""

    finding_id: str
    """Canonical finding ID this result corresponds to."""

    status: ValidationStatus
    """Verification outcome."""

    status_reason: str
    """Human-readable one-sentence explanation of the status decision."""

    baseline_artifact: ValidationArtifact | None
    """Snapshot of the finding in the baseline scan."""

    current_artifact: ValidationArtifact | None
    """Snapshot of the finding in the current scan (``None`` if VERIFIED_FIXED)."""

    risk_score_before: float | None
    """Risk score at baseline time, or ``None`` if unavailable."""

    risk_score_after: float | None
    """
    Risk score at current time.  ``0.0`` for ``VERIFIED_FIXED`` findings.
    ``None`` when the current risk report was not supplied.
    """

    attack_path_count_before: int
    """Number of attack paths in the baseline leading to this finding."""

    attack_path_count_after: int
    """Number of attack paths in the current state leading to this finding."""

    evidence: AnalysisEvidence | None = field(default=None)

    schema_version: str = _RESULT_VERSION

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "schema_version": self.schema_version,
            "result_id": self.result_id,
            "finding_id": self.finding_id,
            "status": self.status.value,
            "status_reason": self.status_reason,
            "baseline_artifact": self.baseline_artifact.to_dict() if self.baseline_artifact else None,
            "current_artifact": self.current_artifact.to_dict() if self.current_artifact else None,
            "risk_score_before": self.risk_score_before,
            "risk_score_after": self.risk_score_after,
            "attack_path_count_before": self.attack_path_count_before,
            "attack_path_count_after": self.attack_path_count_after,
        }
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ValidationResult:
        evidence = None
        if "evidence" in data and data["evidence"] is not None:
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        baseline_a = (
            ValidationArtifact.from_dict(data["baseline_artifact"])
            if data.get("baseline_artifact")
            else None
        )
        current_a = (
            ValidationArtifact.from_dict(data["current_artifact"])
            if data.get("current_artifact")
            else None
        )
        return cls(
            schema_version=data.get("schema_version", _RESULT_VERSION),
            result_id=data["result_id"],
            finding_id=data["finding_id"],
            status=ValidationStatus(data["status"]),
            status_reason=data["status_reason"],
            baseline_artifact=baseline_a,
            current_artifact=current_a,
            risk_score_before=data.get("risk_score_before"),
            risk_score_after=data.get("risk_score_after"),
            attack_path_count_before=int(data.get("attack_path_count_before", 0)),
            attack_path_count_after=int(data.get("attack_path_count_after", 0)),
            evidence=evidence,
        )


# ── ValidationSummary ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ValidationSummary:
    """
    Aggregate statistics across all ``ValidationResult`` objects in a report.

    ``fix_effectiveness_pct`` = (verified_fixed + partially_fixed) /
    total_validated × 100.  Zero when ``total_validated == 0``.

    ``risk_reduced_total`` = Σ max(0, risk_before − risk_after) for each
    result where both scores are available.
    """

    total_validated: int
    """Total number of findings that were validated."""

    verified_fixed: int
    """Count of ``VERIFIED_FIXED`` findings."""

    partially_fixed: int
    """Count of ``PARTIALLY_FIXED`` findings."""

    still_present: int
    """Count of ``STILL_PRESENT`` findings."""

    unverifiable: int
    """Count of ``UNVERIFIABLE`` findings."""

    regression_count: int
    """Count of ``REGRESSION`` findings."""

    risk_reduced_total: float
    """
    Total risk score reduction across all findings with available score data.
    """

    fix_effectiveness_pct: float
    """
    Percentage of validated findings that were fully or partially fixed.
    Range: 0.0 – 100.0.
    """

    schema_version: str = _SUMMARY_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "total_validated": self.total_validated,
            "verified_fixed": self.verified_fixed,
            "partially_fixed": self.partially_fixed,
            "still_present": self.still_present,
            "unverifiable": self.unverifiable,
            "regression_count": self.regression_count,
            "risk_reduced_total": self.risk_reduced_total,
            "fix_effectiveness_pct": self.fix_effectiveness_pct,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ValidationSummary:
        return cls(
            schema_version=data.get("schema_version", _SUMMARY_VERSION),
            total_validated=int(data["total_validated"]),
            verified_fixed=int(data["verified_fixed"]),
            partially_fixed=int(data["partially_fixed"]),
            still_present=int(data["still_present"]),
            unverifiable=int(data.get("unverifiable", 0)),
            regression_count=int(data.get("regression_count", 0)),
            risk_reduced_total=float(data.get("risk_reduced_total", 0.0)),
            fix_effectiveness_pct=float(data.get("fix_effectiveness_pct", 0.0)),
        )


# ── ValidationReport ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ValidationReport:
    """
    Full validation report produced by ``ValidationPipeline``.

    ``results`` is always sorted by ``finding_id`` ascending for determinism.
    ``summary`` is derived from ``results`` and is never stored separately —
    it is always computed fresh at report-creation time.
    """

    report_id: str
    """Deterministic ID: sha256("report:<scope>")[:12]."""

    scope: str
    """
    Scope string identifying what was validated:
    ``"all"`` for :meth:`validate_all`, or the plan ID for
    :meth:`validate_fix_plan`.
    """

    results: tuple[ValidationResult, ...]
    """Sorted ``ValidationResult`` objects (by ``finding_id`` ASC)."""

    summary: ValidationSummary
    """Aggregate statistics derived from ``results``."""

    evidence: AnalysisEvidence | None = field(default=None)

    schema_version: str = _REPORT_VERSION

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {
            "schema_version": self.schema_version,
            "report_id": self.report_id,
            "scope": self.scope,
            "results": [r.to_dict() for r in self.results],
            "summary": self.summary.to_dict(),
        }
        if self.evidence is not None:
            d["evidence"] = self.evidence.to_dict()
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ValidationReport:
        evidence = None
        if "evidence" in data and data["evidence"] is not None:
            evidence = AnalysisEvidence.from_dict(data["evidence"])
        return cls(
            schema_version=data.get("schema_version", _REPORT_VERSION),
            report_id=data["report_id"],
            scope=data.get("scope", "unknown"),
            results=tuple(ValidationResult.from_dict(r) for r in data.get("results", [])),
            summary=ValidationSummary.from_dict(data["summary"]),
            evidence=evidence,
        )


# ══════════════════════════════════════════════════════════════════════════════
# ValidationPipeline
# ══════════════════════════════════════════════════════════════════════════════

class ValidationPipeline:
    """
    Deterministic, read-only validation engine.

    Compare two sets of findings — *baseline* (before) and *current* (after)
    — to determine whether findings were fixed, partially fixed, or remain
    present.

    The pipeline is constructed once and may be called multiple times for
    different findings or plans without re-building lookup tables.

    Args:
        baseline_findings:       Findings from the *before* state (pre-fix).
        current_findings:        Findings from the *after* state (post-fix).
        baseline_risk_report:    Optional ``RiskAttributionReport`` for the
                                 baseline state (used for risk score deltas).
        current_risk_report:     Optional ``RiskAttributionReport`` for the
                                 current state.
        baseline_attack_paths:   Optional attack paths from the baseline run.
        current_attack_paths:    Optional attack paths from the current run.
    """

    def __init__(
        self,
        baseline_findings: list[Finding],
        current_findings: list[Finding],
        baseline_risk_report: RiskAttributionReport | None = None,
        current_risk_report: RiskAttributionReport | None = None,
        baseline_attack_paths: list[AttackPath] | None = None,
        current_attack_paths: list[AttackPath] | None = None,
    ) -> None:
        self._baseline = list(baseline_findings)
        self._current = list(current_findings)
        self._b_rr = baseline_risk_report
        self._c_rr = current_risk_report
        self._b_ap: list[AttackPath] = list(baseline_attack_paths or [])
        self._c_ap: list[AttackPath] = list(current_attack_paths or [])

        # ── O(1) lookup tables ────────────────────────────────────────────────
        self._baseline_by_id: dict[str, Finding] = {f.id: f for f in self._baseline}
        self._current_by_id: dict[str, Finding] = {f.id: f for f in self._current}

        # fingerprint → first matching Finding (fingerprint is non-unique in
        # theory, but rare; first-seen wins for O(1) lookup)
        self._baseline_by_fp: dict[str, Finding] = {}
        for f in self._baseline:
            if f.fingerprint and f.fingerprint not in self._baseline_by_fp:
                self._baseline_by_fp[f.fingerprint] = f

        self._current_by_fp: dict[str, Finding] = {}
        for f in self._current:
            if f.fingerprint and f.fingerprint not in self._current_by_fp:
                self._current_by_fp[f.fingerprint] = f

        # Pre-build per-finding risk score lookups
        self._b_risk: dict[str, float] = {}
        if self._b_rr:
            for rec in self._b_rr.records:
                self._b_risk[rec.finding_id] = rec.severity_weight

        self._c_risk: dict[str, float] = {}
        if self._c_rr:
            for rec in self._c_rr.records:
                self._c_risk[rec.finding_id] = rec.severity_weight

        # Track fixed fingerprints within a single validate_all() / validate_fix_plan()
        # run for REGRESSION detection.  Reset at the start of each full-run method.
        self._fixed_fingerprints: set[str] = set()

    # ── Public API ────────────────────────────────────────────────────────────

    def validate_finding(self, finding_id: str) -> ValidationResult:
        """
        Validate a single baseline finding against the current scan state.

        Args:
            finding_id: The ``Finding.id`` to validate.

        Returns:
            ``ValidationResult`` with the computed status and evidence.
            Returns ``UNVERIFIABLE`` if the finding was not in the baseline.
        """
        baseline = self._baseline_by_id.get(finding_id)
        if baseline is None:
            return self._make_unverifiable(finding_id, "Finding was not present in the baseline scan.")

        current_by_id = self._current_by_id.get(finding_id)
        current_by_fp: Finding | None = None
        if current_by_id is None and baseline.fingerprint:
            current_by_fp = self._current_by_fp.get(baseline.fingerprint)

        status, reason = _determine_status(baseline, current_by_id, current_by_fp)
        return self._build_result(
            finding_id=finding_id,
            status=status,
            reason=reason,
            baseline=baseline,
            current=current_by_id or current_by_fp,
        )

    def validate_fix_candidate(self, candidate: FixCandidate) -> ValidationResult:
        """
        Validate the finding addressed by a ``FixCandidate``.

        Delegates to :meth:`validate_finding` using ``candidate.finding_id``.

        Args:
            candidate: The ``FixCandidate`` whose finding should be validated.

        Returns:
            ``ValidationResult`` for the candidate's ``finding_id``.
        """
        return self.validate_finding(candidate.finding_id)

    def validate_fix_plan(self, plan: FixPlan) -> ValidationReport:
        """
        Validate all findings in a ``FixPlan``; return a scoped report.

        Deduplicated by ``finding_id`` — each finding is validated once even
        if it appears in multiple candidates.

        Args:
            plan: The ``FixPlan`` whose candidates should be validated.

        Returns:
            ``ValidationReport`` with ``scope=plan.plan_id``.
        """
        self._fixed_fingerprints = set()
        seen: set[str] = set()
        results: list[ValidationResult] = []

        for candidate in plan.candidates:
            fid = candidate.finding_id
            if fid in seen:
                continue
            seen.add(fid)
            result = self.validate_finding(fid)
            self._track_fixed(result)
            results.append(result)

        return self._build_report(scope=plan.plan_id, results=results)

    def validate_all(self) -> ValidationReport:
        """
        Validate every baseline finding against the current state.

        Results are sorted by ``finding_id`` ascending.  ``REGRESSION``
        detection is active within this call: if a finding's fingerprint was
        marked VERIFIED_FIXED earlier in the same call and then a current
        finding with the same fingerprint is encountered under a *new* ID,
        it is flagged as ``REGRESSION``.

        Returns:
            ``ValidationReport`` with ``scope="all"``.
        """
        self._fixed_fingerprints = set()
        results: list[ValidationResult] = []

        for fid in sorted(self._baseline_by_id):
            result = self.validate_finding(fid)
            self._track_fixed(result)
            results.append(result)

        # Check for regressions: current findings whose fingerprint matches a
        # now-fixed baseline finding but appear under a new ID.
        regressions = self._detect_regressions(
            {r.finding_id for r in results}
        )
        results.extend(regressions)

        return self._build_report(scope="all", results=results)

    # ── Private helpers ───────────────────────────────────────────────────────

    def _make_unverifiable(self, finding_id: str, reason: str) -> ValidationResult:
        return ValidationResult(
            result_id=_result_id(finding_id),
            finding_id=finding_id,
            status=ValidationStatus.UNVERIFIABLE,
            status_reason=reason,
            baseline_artifact=None,
            current_artifact=None,
            risk_score_before=None,
            risk_score_after=None,
            attack_path_count_before=0,
            attack_path_count_after=0,
            evidence=AnalysisEvidence.from_refs(
                [EvidenceRef(EvidenceKind.FINDING, finding_id)],
                producer=_PRODUCER,
            ),
        )

    def _build_result(
        self,
        finding_id: str,
        status: ValidationStatus,
        reason: str,
        baseline: Finding,
        current: Finding | None,
    ) -> ValidationResult:
        baseline_artifact = _artifact_from_finding(baseline)
        current_artifact = _artifact_from_finding(current) if current is not None else None

        # Risk scores
        b_score: float | None = self._b_risk.get(finding_id, baseline.severity.weight)
        if status == ValidationStatus.VERIFIED_FIXED:
            a_score: float | None = 0.0
        elif current is not None:
            a_score = self._c_risk.get(current.id, current.severity.weight)
        else:
            a_score = self._c_risk.get(finding_id)

        # Attack path counts
        b_ap = _ap_count_for(self._b_ap or None, finding_id)
        c_ap = _ap_count_for(self._c_ap or None, finding_id)

        # Evidence
        evidence_refs = [EvidenceRef(EvidenceKind.FINDING, finding_id)]
        if current is not None and current.id != finding_id:
            evidence_refs.append(EvidenceRef(EvidenceKind.FINDING, current.id))
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        return ValidationResult(
            result_id=_result_id(finding_id),
            finding_id=finding_id,
            status=status,
            status_reason=reason,
            baseline_artifact=baseline_artifact,
            current_artifact=current_artifact,
            risk_score_before=b_score,
            risk_score_after=a_score,
            attack_path_count_before=b_ap,
            attack_path_count_after=c_ap,
            evidence=evidence,
        )

    def _track_fixed(self, result: ValidationResult) -> None:
        """Record fingerprints of VERIFIED_FIXED findings for regression detection."""
        if result.status == ValidationStatus.VERIFIED_FIXED:
            if result.baseline_artifact and result.baseline_artifact.fingerprint:
                self._fixed_fingerprints.add(result.baseline_artifact.fingerprint)

    def _detect_regressions(
        self,
        validated_ids: set[str],
    ) -> list[ValidationResult]:
        """
        Scan current findings for re-emerged vulnerabilities.

        A regression is a current finding whose:
        - ``finding_id`` is NOT in ``validated_ids`` (not a baseline finding)
        - ``fingerprint`` matches a fingerprint marked VERIFIED_FIXED in this run
        """
        regressions: list[ValidationResult] = []
        for f in sorted(self._current, key=lambda x: x.id):
            if f.id in validated_ids:
                continue
            if f.fingerprint and f.fingerprint in self._fixed_fingerprints:
                regressions.append(
                    ValidationResult(
                        result_id=_result_id(f"regression:{f.id}"),
                        finding_id=f.id,
                        status=ValidationStatus.REGRESSION,
                        status_reason=(
                            f"Finding {f.id!r} is a regression: its fingerprint matches "
                            "a baseline finding that was verified as fixed in this run."
                        ),
                        baseline_artifact=None,
                        current_artifact=_artifact_from_finding(f),
                        risk_score_before=None,
                        risk_score_after=self._c_risk.get(f.id, f.severity.weight),
                        attack_path_count_before=0,
                        attack_path_count_after=_ap_count_for(self._c_ap or None, f.id),
                        evidence=AnalysisEvidence.from_refs(
                            [EvidenceRef(EvidenceKind.FINDING, f.id)],
                            producer=_PRODUCER,
                        ),
                    )
                )
        return regressions

    def _build_report(
        self,
        scope: str,
        results: list[ValidationResult],
    ) -> ValidationReport:
        sorted_results = sorted(results, key=lambda r: r.finding_id)
        summary = _build_summary(sorted_results)

        evidence_refs = [EvidenceRef(EvidenceKind.HEURISTIC, f"scope:{scope}")]
        for r in sorted_results[:10]:
            evidence_refs.append(EvidenceRef(EvidenceKind.FINDING, r.finding_id))
        evidence = AnalysisEvidence.from_refs(evidence_refs, producer=_PRODUCER)

        return ValidationReport(
            report_id=_report_id(scope),
            scope=scope,
            results=tuple(sorted_results),
            summary=summary,
            evidence=evidence,
        )
