"""
Core data models for Venruk.

All findings, scores, scan results, and metadata flow through these models.
They are the canonical data contract between scanners, scoring, and reporting.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

# Re-export from versions.py so existing imports of SCAN_RESULT_SCHEMA_VERSION
# from this module continue to work.  The canonical definition lives in
# venruk.core.versions.SCAN_RESULT_V1.
from venruk.core.versions import SCAN_RESULT_V1 as SCAN_RESULT_SCHEMA_VERSION  # noqa: F401

# ─── Enums ────────────────────────────────────────────────────────────────────


class Severity(str, Enum):
    """Finding severity levels, ordered from most to least severe."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

    @property
    def weight(self) -> float:
        """Scoring weight for this severity level."""
        return _SEVERITY_WEIGHTS[self]

    @property
    def emoji(self) -> str:
        """Rich-compatible emoji for terminal output."""
        return _SEVERITY_EMOJIS[self]

    @property
    def color(self) -> str:
        """Rich color name for terminal output."""
        return _SEVERITY_COLORS[self]


_SEVERITY_WEIGHTS: dict[Severity, float] = {
    Severity.CRITICAL: 15.0,
    Severity.HIGH: 8.0,
    Severity.MEDIUM: 3.0,
    Severity.LOW: 1.0,
    Severity.INFO: 0.0,
}

_SEVERITY_EMOJIS: dict[Severity, str] = {
    Severity.CRITICAL: "🔴",
    Severity.HIGH: "🟠",
    Severity.MEDIUM: "🟡",
    Severity.LOW: "🔵",
    Severity.INFO: "ℹ️",
}

_SEVERITY_COLORS: dict[Severity, str] = {
    Severity.CRITICAL: "red bold",
    Severity.HIGH: "dark_orange",
    Severity.MEDIUM: "yellow",
    Severity.LOW: "blue",
    Severity.INFO: "dim",
}


class FindingCategory(str, Enum):
    """Categories of findings that scanners produce."""

    SECURITY = "security"
    QUALITY = "quality"
    SECRET = "secret"
    DEPENDENCY = "dependency"
    ARCHITECTURE = "architecture"
    CONFIGURATION = "configuration"
    PERFORMANCE = "performance"
    COMPLIANCE = "compliance"
    DOCKER = "docker"
    KUBERNETES = "kubernetes"
    IAC = "iac"
    SUPPLY_CHAIN = "supply_chain"


class ConfidenceLevel(str, Enum):
    """Confidence that a finding is a true positive."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

    @property
    def factor(self) -> float:
        """Multiplier for scoring calculations."""
        return _CONFIDENCE_FACTORS[self]


class AIStatus(str, Enum):
    """AI evaluation status of a finding."""

    CONFIRMED = "CONFIRMED"
    LIKELY_TRUE = "LIKELY_TRUE"
    UNCERTAIN = "UNCERTAIN"
    LIKELY_FALSE = "LIKELY_FALSE"
    FALSE_POSITIVE = "FALSE_POSITIVE"


_CONFIDENCE_FACTORS: dict[ConfidenceLevel, float] = {
    ConfidenceLevel.HIGH: 1.0,
    ConfidenceLevel.MEDIUM: 0.7,
    ConfidenceLevel.LOW: 0.4,
    ConfidenceLevel.INFO: 0.0,
}


class ScanMode(str, Enum):
    """How the scan was triggered."""

    QUICK = "quick"  # Default: secrets + quality + basic SAST + deps
    FULL = "full"  # Everything enabled
    CHANGED = "changed"  # Git diff — only changed files
    PR = "pr"  # Pull request review mode
    WATCH = "watch"  # Continuous watch mode
    PROFILE = "profile"  # Profile-based scan


class Grade(str, Enum):
    """Letter grades for scores."""

    A_PLUS = "A+"
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"


# ─── Data Models ──────────────────────────────────────────────────────────────


@dataclass(frozen=True, slots=True)
class Location:
    """Precise code location of a finding."""

    file_path: str
    start_line: int
    end_line: int
    start_col: int | None = None
    end_col: int | None = None
    snippet: str | None = None

    @property
    def short(self) -> str:
        """Human-readable short location string, e.g. 'src/app.py:42'."""
        return f"{self.file_path}:{self.start_line}"


@dataclass(slots=True)
class Finding:
    """
    A single issue discovered by a scanner.

    This is the atomic unit of Venruk's analysis. Every scanner produces
    a list of Findings, which are then scored, deduplicated, and reported.
    """

    # ── Identity ──
    id: str  # Unique rule ID, e.g. "SEC-001", "QUA-003"
    title: str  # Human-readable title
    description: str  # Detailed explanation

    # ── Classification ──
    severity: Severity
    category: FindingCategory
    confidence: ConfidenceLevel

    # ── Location ──
    location: Location

    # ── Source ──
    rule_id: str  # Rule that triggered this finding
    scanner: str  # Scanner name, e.g. "secrets", "sast"

    # ── References (optional) ──
    cwe_id: str | None = None  # CWE-79, CWE-89, etc.
    owasp_id: str | None = None  # A01:2021, A03:2021, etc.
    cvss_score: float | None = None  # 0.0–10.0

    # ── Remediation (optional) ──
    fix_suggestion: str | None = None
    fix_diff: str | None = None  # Unified diff patch
    effort_minutes: int | None = None  # Estimated fix time

    # ── Metadata ──
    references: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    # ── AI Validation ──
    ai_status: AIStatus | None = None
    ai_confidence: float | None = None
    ai_reasoning: str | None = None

    # ── Correlation ──
    is_root_cause: bool = False
    related_findings: list[str] = field(default_factory=list)  # IDs of child findings

    # ── Ownership ──
    owner: str | None = None

    # ── Deduplication ──
    fingerprint: str | None = None  # Content hash for dedup

    # ── Timestamps ──
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))

    def __post_init__(self) -> None:
        """Generate fingerprint if not provided."""
        if self.fingerprint is None:
            import hashlib

            content = f"{self.rule_id}:{self.location.file_path}:{self.location.start_line}"
            self.fingerprint = hashlib.sha256(content.encode()).hexdigest()[:16]

    def to_dict(self) -> dict[str, Any]:
        """
        Serialize finding to a fully-round-trippable dictionary.

        All fields — including ``metadata``, ``tags``, ``fix_diff``,
        ``effort_minutes``, and ``timestamp`` — are included so that
        ``Finding.from_dict(finding.to_dict())`` reconstructs an identical
        object without information loss.

        Forward-compatibility note: consumers must ignore unknown keys;
        backward-compatibility note: ``from_dict`` fills missing optional
        keys from documented defaults.
        """
        return {
            # ── schema marker ──────────────────────────────────────────
            "schema_version": "finding.v1",
            # ── identity ───────────────────────────────────────────────
            "id": self.id,
            "title": self.title,
            "description": self.description,
            # ── classification ─────────────────────────────────────────
            "severity": self.severity.value,
            "category": self.category.value,
            "confidence": self.confidence.value,
            # ── location (all sub-fields for full round-trip) ──────────
            "location": {
                "file": self.location.file_path,
                "start_line": self.location.start_line,
                "end_line": self.location.end_line,
                "start_col": self.location.start_col,
                "end_col": self.location.end_col,
                "snippet": self.location.snippet,
            },
            # ── source ─────────────────────────────────────────────────
            "rule_id": self.rule_id,
            "scanner": self.scanner,
            # ── references ─────────────────────────────────────────────
            "cwe_id": self.cwe_id,
            "owasp_id": self.owasp_id,
            "cvss_score": self.cvss_score,
            # ── remediation ────────────────────────────────────────────
            "fix_suggestion": self.fix_suggestion,
            "fix_diff": self.fix_diff,
            "effort_minutes": self.effort_minutes,
            # ── collections ────────────────────────────────────────────
            "references": list(self.references),
            "tags": list(self.tags),
            # ── metadata: carries reachability, custom enrichment, etc. ──
            "metadata": dict(self.metadata),
            # ── AI validation ──────────────────────────────────────────
            "ai_status": self.ai_status.value if self.ai_status else None,
            "ai_confidence": self.ai_confidence,
            "ai_reasoning": self.ai_reasoning,
            # ── correlation ────────────────────────────────────────────
            "is_root_cause": self.is_root_cause,
            "related_findings": list(self.related_findings),
            # ── ownership / dedup ──────────────────────────────────────
            "owner": self.owner,
            "fingerprint": self.fingerprint,
            # ── timestamp ──────────────────────────────────────────────
            "timestamp": self.timestamp.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Finding":
        """
        Reconstruct a Finding from a serialized dictionary.

        Forward compatibility: unknown keys are silently ignored.
        Backward compatibility: missing optional keys use safe defaults
        identical to the dataclass field defaults.

        The reconstructed object satisfies::

            Finding.from_dict(f.to_dict()) == f

        for every field that ``to_dict()`` serialises (identity is checked
        field-by-field since Finding is a mutable dataclass without __eq__).
        """
        loc_d = data["location"]
        loc = Location(
            file_path=loc_d.get("file") or loc_d.get("file_path", ""),
            start_line=int(loc_d["start_line"]),
            end_line=int(loc_d["end_line"]),
            start_col=loc_d.get("start_col"),
            end_col=loc_d.get("end_col"),
            snippet=loc_d.get("snippet"),
        )

        ai_status_raw = data.get("ai_status")
        ai_status = AIStatus(ai_status_raw) if ai_status_raw else None

        ts_raw = data.get("timestamp")
        if ts_raw:
            timestamp = datetime.fromisoformat(ts_raw)
        else:
            timestamp = datetime.now(UTC)

        return cls(
            id=data["id"],
            title=data["title"],
            description=data["description"],
            severity=Severity(data["severity"]),
            category=FindingCategory(data["category"]),
            confidence=ConfidenceLevel(data["confidence"]),
            location=loc,
            rule_id=data["rule_id"],
            scanner=data["scanner"],
            cwe_id=data.get("cwe_id"),
            owasp_id=data.get("owasp_id"),
            cvss_score=data.get("cvss_score"),
            fix_suggestion=data.get("fix_suggestion"),
            fix_diff=data.get("fix_diff"),
            effort_minutes=data.get("effort_minutes"),
            references=list(data.get("references") or []),
            tags=list(data.get("tags") or []),
            metadata=dict(data.get("metadata") or {}),
            ai_status=ai_status,
            ai_confidence=data.get("ai_confidence"),
            ai_reasoning=data.get("ai_reasoning"),
            is_root_cause=bool(data.get("is_root_cause", False)),
            related_findings=list(data.get("related_findings") or []),
            owner=data.get("owner"),
            fingerprint=data.get("fingerprint"),
            timestamp=timestamp,
        )


@dataclass(slots=True)
class ScoreCard:
    """
    Multi-dimensional quality score for a scanned project.

    Each dimension is scored 0–100, with an overall CTO Score
    and a letter grade from A+ to F.
    """

    security_score: float = 100.0
    quality_score: float = 100.0
    maintainability_score: float = 100.0
    architecture_score: float = 100.0
    compliance_score: float = 100.0
    overall_score: float = 100.0
    grade: Grade = Grade.A_PLUS

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dictionary for reports."""
        return {
            "security": round(self.security_score, 1),
            "quality": round(self.quality_score, 1),
            "maintainability": round(self.maintainability_score, 1),
            "architecture": round(self.architecture_score, 1),
            "compliance": round(self.compliance_score, 1),
            "overall": round(self.overall_score, 1),
            "grade": self.grade.value,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ScoreCard":
        """Reconstruct from a serialized dictionary. Unknown keys are ignored."""
        return cls(
            security_score=float(data.get("security", 100.0)),
            quality_score=float(data.get("quality", 100.0)),
            maintainability_score=float(data.get("maintainability", 100.0)),
            architecture_score=float(data.get("architecture", 100.0)),
            compliance_score=float(data.get("compliance", 100.0)),
            overall_score=float(data.get("overall", 100.0)),
            grade=Grade(data.get("grade", Grade.A_PLUS.value)),
        )


@dataclass(slots=True)
class ProjectManifest:
    """
    Describes a discovered project — its languages, frameworks,
    package managers, and file inventory.

    Produced by the Discovery Engine.
    """

    root_path: str
    languages: dict[str, float] = field(default_factory=dict)  # lang → percentage
    frameworks: list[str] = field(default_factory=list)
    package_managers: list[str] = field(default_factory=list)
    file_count: int = 0
    line_count: int = 0
    source_files: list[str] = field(default_factory=list)
    config_files: list[str] = field(default_factory=list)
    iac_files: list[str] = field(default_factory=list)
    docker_files: list[str] = field(default_factory=list)
    k8s_files: list[str] = field(default_factory=list)

    @property
    def primary_language(self) -> str | None:
        """Return the dominant language by percentage."""
        if not self.languages:
            return None
        return max(self.languages, key=self.languages.get)  # type: ignore[arg-type]


@dataclass(slots=True)
class ScanContext:
    """
    Context passed to each scanner plugin during execution.

    Contains the project manifest, configuration, and shared state.
    """

    manifest: ProjectManifest
    config: dict[str, Any] = field(default_factory=dict)
    changed_files: list[str] | None = None  # If incremental scan
    scan_mode: ScanMode = ScanMode.QUICK
    cache_dir: str | None = None


@dataclass(slots=True)
class ScanResult:
    """
    Complete result of a Venruk scan.

    Aggregates all findings, scores, and metadata from a single scan run.
    This is the top-level output that gets serialized to reports.
    """

    # ── Identity ──
    scan_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    project_name: str = ""

    # ── Timing ──
    # scan_started_at / scan_completed_at are the authoritative lifecycle
    # epochs, captured by ScanService before and after pipeline execution.
    # They are None when ScanResult is constructed outside a live scan
    # (e.g. offline report generation, tests).
    # timestamp is kept as an explicit backward-compat field; ScanService
    # sets it to scan_completed_at so existing consumers are unaffected.
    scan_started_at: datetime | None = None
    scan_completed_at: datetime | None = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    duration_seconds: float = 0.0

    # ── Results ──
    findings: list[Finding] = field(default_factory=list)
    scores: ScoreCard = field(default_factory=ScoreCard)

    # ── Metadata ──
    scanners_run: list[str] = field(default_factory=list)
    scan_mode: ScanMode = ScanMode.QUICK
    profile: str | None = None
    files_scanned: int = 0
    lines_scanned: int = 0
    languages_detected: list[str] = field(default_factory=list)
    frameworks_detected: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    # ── Aggregated counts ──
    @property
    def critical_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.CRITICAL)

    @property
    def high_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.HIGH)

    @property
    def medium_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.MEDIUM)

    @property
    def low_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.LOW)

    @property
    def info_count(self) -> int:
        return sum(1 for f in self.findings if f.severity == Severity.INFO)

    @property
    def total_count(self) -> int:
        return len(self.findings)

    def findings_by_severity(self) -> dict[Severity, list[Finding]]:
        """Group findings by severity level."""
        result: dict[Severity, list[Finding]] = {s: [] for s in Severity}
        for finding in self.findings:
            result[finding.severity].append(finding)
        return result

    def findings_by_category(self) -> dict[FindingCategory, list[Finding]]:
        """Group findings by category."""
        result: dict[FindingCategory, list[Finding]] = {}
        for finding in self.findings:
            result.setdefault(finding.category, []).append(finding)
        return result

    def findings_by_scanner(self) -> dict[str, list[Finding]]:
        """Group findings by scanner name."""
        result: dict[str, list[Finding]] = {}
        for finding in self.findings:
            result.setdefault(finding.scanner, []).append(finding)
        return result

    def has_critical(self) -> bool:
        """Check if any critical findings exist (for CI gate)."""
        return self.critical_count > 0

    def to_dict(self) -> dict[str, Any]:
        """
        Serialize the complete scan result for JSON export.

        The output is fully round-trippable via ``ScanResult.from_dict()``.
        All findings are serialized via ``Finding.to_dict()`` which now
        includes metadata, tags, fix_diff, effort_minutes, and timestamp.
        The ``metadata`` block (attack_paths.v1, reachability.v2, etc.) is
        preserved verbatim.
        """
        return {
            "schema_version": SCAN_RESULT_SCHEMA_VERSION,
            "scan_id": self.scan_id,
            "project_name": self.project_name,
            "timestamp": self.timestamp.isoformat(),
            "scan_started_at": self.scan_started_at.isoformat() if self.scan_started_at else None,
            "scan_completed_at": self.scan_completed_at.isoformat() if self.scan_completed_at else None,
            "duration_seconds": round(self.duration_seconds, 2),
            "scan_mode": self.scan_mode.value,
            "profile": self.profile,
            "files_scanned": self.files_scanned,
            "lines_scanned": self.lines_scanned,
            "languages": self.languages_detected,
            "frameworks": self.frameworks_detected,
            "scanners_run": self.scanners_run,
            "scores": self.scores.to_dict(),
            "summary": {
                "total": self.total_count,
                "critical": self.critical_count,
                "high": self.high_count,
                "medium": self.medium_count,
                "low": self.low_count,
                "info": self.info_count,
            },
            "findings": [f.to_dict() for f in self.findings],
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ScanResult":
        """
        Reconstruct a ScanResult from a serialized dictionary.

        Design contract
        ---------------
        - Forward compatibility: unknown top-level keys are ignored.
        - Backward compatibility: every missing optional key falls back to
          its dataclass default value.
        - ``ScanResult.from_dict(scan.to_dict())`` must produce an object
          that compares field-by-field equal to the original for all
          serialisable fields.
        - The ``metadata`` block is preserved verbatim so that all
          intelligence sub-blocks (attack_paths.v1, reachability.v2, etc.)
          survive a full round-trip without loss.
        - Findings are reconstructed via ``Finding.from_dict()`` which
          preserves metadata, reachability, tags, fix_diff, etc.

        Supported schema versions: ``scan_result.v1``.
        Future versions may add a migration step here before this guard.
        """
        def _parse_dt(val: str | None) -> datetime | None:
            if not val:
                return None
            return datetime.fromisoformat(val)

        scores_raw = data.get("scores") or {}
        scores = ScoreCard.from_dict(scores_raw) if scores_raw else ScoreCard()

        findings = [Finding.from_dict(f) for f in data.get("findings") or []]

        return cls(
            scan_id=data.get("scan_id") or str(uuid.uuid4())[:8],
            project_name=data.get("project_name", ""),
            timestamp=_parse_dt(data.get("timestamp")) or datetime.now(UTC),
            scan_started_at=_parse_dt(data.get("scan_started_at")),
            scan_completed_at=_parse_dt(data.get("scan_completed_at")),
            duration_seconds=float(data.get("duration_seconds", 0.0)),
            scan_mode=ScanMode(data["scan_mode"]) if data.get("scan_mode") else ScanMode.QUICK,
            profile=data.get("profile"),
            files_scanned=int(data.get("files_scanned", 0)),
            lines_scanned=int(data.get("lines_scanned", 0)),
            languages_detected=list(data.get("languages") or []),
            frameworks_detected=list(data.get("frameworks") or []),
            scanners_run=list(data.get("scanners_run") or []),
            scores=scores,
            findings=findings,
            metadata=dict(data.get("metadata") or {}),
        )
