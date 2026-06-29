"""Diff engine — compare snapshots and workspace read models."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.contracts.snapshot import IntelligenceSnapshot
from venruk.workspace.models import EngineeringWorkspace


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
        }
    repo = source.get("repository_summary", {})
    health = source.get("health", {})
    return {
        "finding_count": repo.get("finding_count", 0),
        "critical_count": repo.get("critical_count", 0),
        "high_count": repo.get("high_count", 0),
        "overall_score": repo.get("overall_score", 0.0),
        "health_status": health.get("status", "unknown"),
    }


def diff_workspaces(
    before: EngineeringWorkspace | None,
    after: EngineeringWorkspace,
) -> WorkspaceDiff:
    """Diff two workspace read models."""
    if before is None:
        after_m = _summary_metrics(after)
        return WorkspaceDiff(
            snapshot_id_before=None,
            snapshot_id_after=after.snapshot_id,
            finding_count_delta=after_m["finding_count"],
            critical_delta=after_m["critical_count"],
            high_delta=after_m["high_count"],
            score_delta=0.0,
            health_status_changed=False,
            summary={"message": "first_snapshot", **after_m},
        )

    b = _summary_metrics(before)
    a = _summary_metrics(after)
    return WorkspaceDiff(
        snapshot_id_before=before.snapshot_id,
        snapshot_id_after=after.snapshot_id,
        finding_count_delta=a["finding_count"] - b["finding_count"],
        critical_delta=a["critical_count"] - b["critical_count"],
        high_delta=a["high_count"] - b["high_count"],
        score_delta=round(a["overall_score"] - b["overall_score"], 2),
        health_status_changed=b["health_status"] != a["health_status"],
        summary={
            "before": b,
            "after": a,
        },
    )


def diff_snapshots(
    before: IntelligenceSnapshot | None,
    after: IntelligenceSnapshot,
) -> WorkspaceDiff:
    """Diff two intelligence snapshots."""
    if before is None:
        a = _summary_metrics(after.workspace)
        return WorkspaceDiff(
            snapshot_id_before=None,
            snapshot_id_after=after.snapshot_id,
            finding_count_delta=a["finding_count"],
            critical_delta=a["critical_count"],
            high_delta=a["high_count"],
            score_delta=0.0,
            health_status_changed=False,
            summary={"message": "first_snapshot", **a},
        )

    b = _summary_metrics(before.workspace)
    a = _summary_metrics(after.workspace)
    return WorkspaceDiff(
        snapshot_id_before=before.snapshot_id,
        snapshot_id_after=after.snapshot_id,
        finding_count_delta=a["finding_count"] - b["finding_count"],
        critical_delta=a["critical_count"] - b["critical_count"],
        high_delta=a["high_count"] - b["high_count"],
        score_delta=round(a["overall_score"] - b["overall_score"], 2),
        health_status_changed=b["health_status"] != a["health_status"],
        summary={"before": b, "after": a},
    )
