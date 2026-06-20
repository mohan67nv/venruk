"""Runtime incident → finding correlation (Wave D)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.governance.runtime_hooks import GovernanceContextUpdate
from venruk.platform import PlatformProvenance, PlatformVersion, generate_id
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class CorrelatedFinding:
    finding_id: str
    title: str
    severity: str
    score: float
    match_reason: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "title": self.title,
            "severity": self.severity,
            "score": self.score,
            "match_reason": self.match_reason,
        }


@dataclass(frozen=True)
class RuntimeCorrelationResult:
    event_id: str
    source: str
    correlated_findings: tuple[CorrelatedFinding, ...]
    governance_update: GovernanceContextUpdate | None
    correlation_id: str = field(default="")
    platform_version: PlatformVersion = field(
        default_factory=lambda: PlatformVersion(
            platform_api_version="runtime-correlation/1.0", engine_version="1.0.0"
        )
    )
    provenance: PlatformProvenance = field(
        default_factory=lambda: PlatformProvenance(
            engine_name="runtime-correlator", engine_version="1.0.0"
        )
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "correlation_id": self.correlation_id or generate_id("corr", self.event_id),
            "event_id": self.event_id,
            "source": self.source,
            "correlated_findings": [f.to_dict() for f in self.correlated_findings],
            "finding_count": len(self.correlated_findings),
            "platform_version": self.platform_version.to_dict(),
            "provenance": {
                "engine_name": self.provenance.engine_name,
                "engine_version": self.provenance.engine_version,
            },
        }


class RuntimeCorrelator:
    """Match runtime incidents to workspace findings — composition only."""

    def correlate(
        self,
        workspace: EngineeringWorkspace,
        *,
        source: str,
        payload: dict[str, Any],
        governance_update: GovernanceContextUpdate | None = None,
    ) -> RuntimeCorrelationResult:
        event_id = str(payload.get("id") or payload.get("event_id") or source)
        needles = _extract_needles(source, payload)
        hits: list[CorrelatedFinding] = []
        for finding in workspace.findings:
            fd = _finding_dict(finding)
            fid = str(fd.get("id") or fd.get("finding_id") or "")
            title = str(fd.get("title") or fd.get("rule_id") or "")
            severity = str(fd.get("severity") or "")
            file_path = str(
                fd.get("file_path")
                or (fd.get("location") or {}).get("file_path", "")
            )
            hay = f"{title} {file_path} {fd.get('description', '')}".lower()
            score = 0.0
            reasons: list[str] = []
            for needle in needles:
                if needle and needle in hay:
                    score += 1.0
                    reasons.append(needle)
            if score > 0:
                hits.append(
                    CorrelatedFinding(
                        finding_id=fid or generate_id("finding", title),
                        title=title,
                        severity=severity,
                        score=score,
                        match_reason=", ".join(reasons[:3]),
                    )
                )
        hits.sort(key=lambda h: h.score, reverse=True)
        corr_id = generate_id("corr", event_id, workspace.workspace_id)
        return RuntimeCorrelationResult(
            event_id=event_id,
            source=source,
            correlated_findings=tuple(hits[:10]),
            governance_update=governance_update,
            correlation_id=corr_id,
        )


def _extract_needles(source: str, payload: dict[str, Any]) -> list[str]:
    needles: list[str] = []
    for key in ("title", "message", "summary", "file", "path", "service"):
        val = payload.get(key)
        if val:
            needles.append(str(val).lower())
    issue = payload.get("issue") or {}
    for key in ("title", "message", "culprit"):
        val = issue.get(key)
        if val:
            needles.append(str(val).lower())
    if source.startswith("kubernetes"):
        workloads = payload.get("workloads") or payload.get("deployments") or []
        for item in workloads:
            if isinstance(item, str):
                needles.append(item.lower())
            elif isinstance(item, dict):
                for key in ("name", "service", "deployment"):
                    val = item.get(key)
                    if val:
                        needles.append(str(val).lower())
        for key, val in payload.items():
            if key.startswith("k8s.needle.") and val:
                needles.append(str(val).lower())
    if source:
        needles.append(source.lower())
    return list(dict.fromkeys(needles))


def _finding_dict(finding: Any) -> dict[str, Any]:
    if hasattr(finding, "to_dict"):
        return finding.to_dict()
    if isinstance(finding, dict):
        return finding
    return {"title": str(finding)}
