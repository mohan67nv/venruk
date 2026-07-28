"""ENG-0208 — Scenario Engine — what-if simulation (Sprint 3 MVP)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

ScenarioKind = Literal["security", "quality"]


@dataclass(frozen=True)
class ScenarioPath:
    """A single what-if remediation path with projected outcome."""

    scenario_id: str
    kind: ScenarioKind
    title: str
    baseline_metric: str
    baseline_value: float
    projected_value: float
    delta: float
    trend_direction: Literal["improving", "stable", "degrading"]
    evidence_refs: tuple[str, ...]
    confidence: Literal["high", "medium", "low"] = "medium"

    def to_dict(self) -> dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "kind": self.kind,
            "title": self.title,
            "baseline_metric": self.baseline_metric,
            "baseline_value": self.baseline_value,
            "projected_value": self.projected_value,
            "delta": self.delta,
            "trend_direction": self.trend_direction,
            "evidence_refs": list(self.evidence_refs),
            "confidence": self.confidence,
        }

    def has_evidence(self) -> bool:
        return len(self.evidence_refs) >= 1


class ScenarioEngine:
    """
    MVP what-if engine — security and quality scenarios over workspace + intelligence.

    Gen8 upgrade: causal simulation with fleet outcome priors.
    """

    def simulate(
        self,
        workspace: Any,
        intelligence: Any | None = None,
    ) -> tuple[ScenarioPath, ...]:
        paths: list[ScenarioPath] = []
        security = self._security_fix_critical(workspace)
        if security is not None:
            paths.append(security)
        quality = self._quality_reduce_high_findings(workspace)
        if quality is not None:
            paths.append(quality)
        return tuple(paths)

    def _security_fix_critical(self, workspace: Any) -> ScenarioPath | None:
        findings = getattr(workspace, "findings", None) or []
        repo = getattr(workspace, "repository_summary", None)
        critical = sum(
            1
            for f in findings
            if str(getattr(getattr(f, "severity", None), "value", getattr(f, "severity", ""))).lower()
            == "critical"
        )
        if critical == 0 and not findings:
            return None

        overall = float(getattr(repo, "overall_score", 0.0) or 0.0)
        projected_score = min(100.0, overall + critical * 5.0)
        return ScenarioPath(
            scenario_id="scenario.security.fix_critical",
            kind="security",
            title="Fix all critical findings",
            baseline_metric="critical_count",
            baseline_value=float(critical),
            projected_value=0.0,
            delta=-float(critical),
            trend_direction="improving",
            evidence_refs=("findings.severity", "repository_summary.overall_score"),
            confidence="high" if critical > 0 else "medium",
        )

    def _quality_reduce_high_findings(self, workspace: Any) -> ScenarioPath | None:
        findings = getattr(workspace, "findings", None) or []
        high = sum(
            1
            for f in findings
            if str(getattr(getattr(f, "severity", None), "value", getattr(f, "severity", ""))).lower()
            in {"critical", "high"}
        )
        if high == 0 and not findings:
            return None

        repo = getattr(workspace, "repository_summary", None)
        grade = str(getattr(repo, "grade", "C") or "C")
        grade_map = {"A": 4, "B": 3, "C": 2, "D": 1, "F": 0}
        baseline_grade = float(grade_map.get(grade[0].upper(), 2))
        projected_grade = min(4.0, baseline_grade + (1.0 if high > 2 else 0.5))
        return ScenarioPath(
            scenario_id="scenario.quality.reduce_high",
            kind="quality",
            title="Remediate high-severity findings",
            baseline_metric="high_severity_count",
            baseline_value=float(high),
            projected_value=max(0.0, float(high) - min(3.0, float(high))),
            delta=-min(3.0, float(high)),
            trend_direction="improving" if high > 0 else "stable",
            evidence_refs=("findings.severity", "repository_summary.grade"),
            confidence="medium",
        )
