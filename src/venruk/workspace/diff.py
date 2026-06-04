"""Diff engine — compare snapshots and workspace read models."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.contracts.snapshot import IntelligenceSnapshot
from venruk.workspace.models import EngineeringWorkspace

PR_COMMENT_BYTE_LIMIT = 60_000

_SEVERITY_RANK = {
    "info": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}


@dataclass(frozen=True)
class WorkspaceDiff:
    snapshot_id_before: str | None
    snapshot_id_after: str
    finding_count_delta: int
    critical_delta: int
    high_delta: int
    score_delta: float
    health_status_changed: bool
    summary: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot_id_before": self.snapshot_id_before,
            "snapshot_id_after": self.snapshot_id_after,
            "finding_count_delta": self.finding_count_delta,
            "critical_delta": self.critical_delta,
            "high_delta": self.high_delta,
            "score_delta": self.score_delta,
            "health_status_changed": self.health_status_changed,
            "summary": self.summary,
        }


@dataclass(frozen=True)
class DiffResult:
    """PR-grade delta — finding-level introduced/fixed/regressed plus summary deltas."""

    base_snapshot_id: str | None
    head_snapshot_id: str
    introduced: int
    fixed: int
    regressed: int
    finding_count_delta: int
    critical_delta: int
    high_delta: int
    score_delta: float
    health_status_changed: bool
    auto_fixable: int
    summary: dict[str, Any]

    @property
    def snapshot_id_before(self) -> str | None:
        return self.base_snapshot_id

    @property
    def snapshot_id_after(self) -> str:
        return self.head_snapshot_id

    def to_dict(self) -> dict[str, Any]:
        return {
            "base_snapshot_id": self.base_snapshot_id,
            "head_snapshot_id": self.head_snapshot_id,
            "snapshot_id_before": self.base_snapshot_id,
            "snapshot_id_after": self.head_snapshot_id,
            "introduced": self.introduced,
            "fixed": self.fixed,
            "regressed": self.regressed,
            "finding_count_delta": self.finding_count_delta,
            "critical_delta": self.critical_delta,
            "high_delta": self.high_delta,
            "score_delta": self.score_delta,
            "health_status_changed": self.health_status_changed,
            "auto_fixable": self.auto_fixable,
            "summary": self.summary,
        }

    def as_workspace_diff(self) -> WorkspaceDiff:
        return WorkspaceDiff(
            snapshot_id_before=self.base_snapshot_id,
            snapshot_id_after=self.head_snapshot_id,
            finding_count_delta=self.finding_count_delta,
            critical_delta=self.critical_delta,
            high_delta=self.high_delta,
            score_delta=self.score_delta,
            health_status_changed=self.health_status_changed,
            summary=self.summary,
        )


def _summary_metrics(source: EngineeringWorkspace | dict[str, Any]) -> dict[str, Any]:
    if isinstance(source, EngineeringWorkspace):
        repo = source.repository_summary
        health = source.health
        return {
            "finding_count": repo.finding_count,
            "critical_count": repo.critical_count,
            "high_count": repo.high_count,
            "overall_score": repo.overall_score,
            "health_status": health.status,
            "grade": repo.grade,
        }
    repo = source.get("repository_summary", {})
    health = source.get("health", {})
    return {
        "finding_count": repo.get("finding_count", 0),
        "critical_count": repo.get("critical_count", 0),
        "high_count": repo.get("high_count", 0),
        "overall_score": repo.get("overall_score", 0.0),
        "health_status": health.get("status", "unknown"),
        "grade": repo.get("grade", "N/A"),
    }


def _findings_from_source(source: IntelligenceSnapshot | EngineeringWorkspace) -> tuple[Any, ...]:
    if isinstance(source, EngineeringWorkspace):
        return source.findings
    return tuple(source.workspace.get("findings", []))


def _snapshot_id_from_source(source: IntelligenceSnapshot | EngineeringWorkspace) -> str:
    if isinstance(source, IntelligenceSnapshot):
        return source.snapshot_id
    return source.snapshot_id or source.workspace_id


def _summary_from_source(source: IntelligenceSnapshot | EngineeringWorkspace) -> dict[str, Any]:
    if isinstance(source, EngineeringWorkspace):
        return _summary_metrics(source)
    return _summary_metrics(source.workspace)


def _finding_key(finding: Any) -> str:
    if isinstance(finding, dict):
        location = finding.get("location", {})
        rule_id = finding.get("rule_id") or finding.get("id") or ""
        return f"{rule_id}:{location.get('file_path', '')}:{location.get('start_line', 0)}"
    location = finding.location
    return f"{finding.rule_id}:{location.file_path}:{location.start_line}"


def _finding_file_path(finding: Any) -> str:
    if isinstance(finding, dict):
        location = finding.get("location", {})
        return str(location.get("file_path", "") or "")
    return str(getattr(finding.location, "file_path", "") or "")


def derive_changed_paths(
    base: IntelligenceSnapshot | EngineeringWorkspace | None,
    head: IntelligenceSnapshot | EngineeringWorkspace,
) -> tuple[str, ...] | None:
    """File paths with introduced or fixed findings vs parent snapshot."""
    if base is None:
        return None
    before_findings = _findings_from_source(base)
    after_findings = _findings_from_source(head)
    base_map = {_finding_key(f): _finding_file_path(f) for f in before_findings}
    head_map = {_finding_key(f): _finding_file_path(f) for f in after_findings}
    base_keys = set(base_map)
    head_keys = set(head_map)
    changed: set[str] = set()
    for key in head_keys - base_keys:
        path = head_map[key]
        if path:
            changed.add(path)
    for key in base_keys - head_keys:
        path = base_map[key]
        if path:
            changed.add(path)
    return tuple(sorted(changed)) if changed else ()


def _finding_delta_from_findings(
    before_findings: tuple[Any, ...] | None,
    after_findings: tuple[Any, ...],
) -> tuple[int, int, int, int]:
    if before_findings is None:
        auto_fixable = sum(1 for f in after_findings if _finding_auto_fixable(f))
        return len(after_findings), 0, 0, auto_fixable

    base_map = {_finding_key(f): _finding_severity(f) for f in before_findings}
    head_map = {_finding_key(f): _finding_severity(f) for f in after_findings}
    base_keys = set(base_map)
    head_keys = set(head_map)

    introduced_keys = head_keys - base_keys
    fixed = len(base_keys - head_keys)
    introduced = len(introduced_keys)
    regressed = sum(
        1
        for key in base_keys & head_keys
        if _severity_rank(head_map[key]) > _severity_rank(base_map[key])
    )
    auto_fixable = sum(
        1
        for f in after_findings
        if _finding_key(f) in introduced_keys and _finding_auto_fixable(f)
    )
    return introduced, fixed, regressed, auto_fixable


def _finding_severity(finding: Any) -> str:
    if isinstance(finding, dict):
        severity = finding.get("severity", "medium")
    else:
        severity = getattr(finding, "severity", "medium")
    if hasattr(severity, "value"):
        return str(severity.value).lower()
    return str(severity).lower()


def _finding_auto_fixable(finding: Any) -> bool:
    if isinstance(finding, dict):
        return bool(finding.get("fix_suggestion") or finding.get("fix_diff"))
    return bool(getattr(finding, "fix_suggestion", None) or getattr(finding, "fix_diff", None))


def _severity_rank(severity: str) -> int:
    return _SEVERITY_RANK.get(severity.lower(), 0)


def _finding_delta(
    before: IntelligenceSnapshot | EngineeringWorkspace | None,
    after: IntelligenceSnapshot | EngineeringWorkspace,
) -> tuple[int, int, int, int]:
    after_findings = _findings_from_source(after)
    if before is None:
        return _finding_delta_from_findings(None, after_findings)
    before_findings = _findings_from_source(before)
    return _finding_delta_from_findings(before_findings, after_findings)


class DiffEngine:
    """Compare base vs head scans — deterministic DiffResult for PR surfaces."""

    @staticmethod
    def compute(
        base: IntelligenceSnapshot | EngineeringWorkspace | None,
        head: IntelligenceSnapshot | EngineeringWorkspace,
    ) -> DiffResult:
        head_id = _snapshot_id_from_source(head)
        if base is None:
            after_m = _summary_from_source(head)
            introduced, fixed, regressed, auto_fixable = _finding_delta(None, head)
            return DiffResult(
                base_snapshot_id=None,
                head_snapshot_id=head_id,
                introduced=introduced,
                fixed=fixed,
                regressed=regressed,
                finding_count_delta=after_m["finding_count"],
                critical_delta=after_m["critical_count"],
                high_delta=after_m["high_count"],
                score_delta=0.0,
                health_status_changed=False,
                auto_fixable=auto_fixable,
                summary={"message": "first_snapshot", **after_m},
            )

        b = _summary_from_source(base)
        a = _summary_from_source(head)
        introduced, fixed, regressed, auto_fixable = _finding_delta(base, head)

        return DiffResult(
            base_snapshot_id=_snapshot_id_from_source(base),
            head_snapshot_id=head_id,
            introduced=introduced,
            fixed=fixed,
            regressed=regressed,
            finding_count_delta=a["finding_count"] - b["finding_count"],
            critical_delta=a["critical_count"] - b["critical_count"],
            high_delta=a["high_count"] - b["high_count"],
            score_delta=round(a["overall_score"] - b["overall_score"], 2),
            health_status_changed=b["health_status"] != a["health_status"],
            auto_fixable=auto_fixable,
            summary={"before": b, "after": a},
        )


def diff_workspaces(
    before: EngineeringWorkspace | None,
    after: EngineeringWorkspace,
) -> WorkspaceDiff:
    """Diff two workspace read models."""
    return DiffEngine.compute(before, after).as_workspace_diff()


def diff_snapshots(
    before: IntelligenceSnapshot | None,
    after: IntelligenceSnapshot,
) -> WorkspaceDiff:
    """Diff two intelligence snapshots."""
    return DiffEngine.compute(before, after).as_workspace_diff()
