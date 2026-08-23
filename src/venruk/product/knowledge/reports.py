"""Report Generators (K3) — engineering, CTO, executive, technical-debt reports.

Executive/CTO narrative sections REUSE PC-02 ``NarrativeEngine.executive_summary()``
only — no second narrative path (program §10). Guardrail rejection falls back to
deterministic metric tables (§18).
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.product.delight.guardrails import GuardrailRejection
from venruk.product.knowledge.models import EngineeringReport, KnowledgeObject, REPORT_KINDS
from venruk.product.voice.narrative_engine import get_narrative_engine

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.workspace.models import EngineeringWorkspace

PC02_NARRATIVE_REF = "pc-02-voice"
PC02_EXECUTIVE_SUMMARY = "executive_summary"

_KIND_AUDIENCE: dict[str, str] = {
    "engineering": "engineering",
    "cto": "cto",
    "executive": "executive",
    "technical_debt": "engineering",
    "due_diligence": "investor",
}

_REPORT_SECTIONS: dict[str, tuple[str, ...]] = {
    "engineering": ("metric", "component", "risk", "debt"),
    "cto": ("metric", "risk", "decision", "capability"),
    "executive": ("metric", "risk", "capability"),
    "technical_debt": ("debt", "metric", "component", "risk"),
    "due_diligence": ("metric", "risk", "debt", "evidence"),
}


def _objects_by_type(objects: list[KnowledgeObject]) -> dict[str, KnowledgeObject]:
    by_type: dict[str, KnowledgeObject] = {}
    for obj in objects:
        if obj.type not in by_type or not obj.stale:
            by_type[obj.type] = obj
    return by_type


def _object_section(obj: KnowledgeObject) -> dict[str, Any]:
    return {
        "id": obj.type,
        "title": obj.title,
        "object_id": obj.object_id,
        "body": dict(obj.body),
        "evidence_refs": list(obj.evidence_refs),
        "confidence": obj.confidence,
        "source": "knowledge_object",
    }


def _deterministic_narrative_table(
    workspace: EngineeringWorkspace,
    intelligence: IntelligenceBundle,
) -> dict[str, Any]:
    """Fallback when PC-02 guardrails reject narrative (§18)."""
    repo = workspace.repository_summary
    eng = intelligence.engineering
    debt = eng.technical_debt_summary if isinstance(eng.technical_debt_summary, dict) else {}
    return {
        "id": "executive_summary_fallback",
        "title": "Executive Summary (deterministic)",
        "body": {
            "grade": getattr(repo, "grade", "n/a"),
            "health_score": getattr(repo, "overall_score", 0.0),
            "finding_count": getattr(repo, "finding_count", 0),
            "debt_by_severity": debt.get("by_severity", {}),
        },
        "evidence_refs": [f"repo={workspace.repo_id}", f"scan={workspace.scan_id}"],
        "source": "deterministic_fallback",
        "guardrail_fallback": True,
    }


class ReportGenerators:
    """Produce audience-specific EngineeringReports from Knowledge Objects."""

    def __init__(self, *, project_root: Path | str = ".") -> None:
        self._root = Path(project_root).resolve()

    def generate(
        self,
        kind: str,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
        objects: list[KnowledgeObject],
        *,
        audience: str | None = None,
    ) -> EngineeringReport:
        if kind not in REPORT_KINDS:
            raise ValueError(f"Unknown report kind: {kind}")

        resolved_audience = audience or _KIND_AUDIENCE.get(kind, "engineering")
        by_type = _objects_by_type(objects)
        sections: list[dict[str, Any]] = []
        narrative_refs: list[str] = []

        for obj_type in _REPORT_SECTIONS.get(kind, ()):
            obj = by_type.get(obj_type)
            if obj is not None:
                sections.append(_object_section(obj))

        if kind in ("cto", "executive", "due_diligence"):
            narrative_section, refs = self._narrative_section(workspace, intelligence)
            sections.insert(0, narrative_section)
            narrative_refs.extend(refs)

        if not sections:
            raise ValueError(f"No knowledge objects available for report kind: {kind}")

        metrics = self._metrics(workspace, intelligence, by_type)
        return EngineeringReport.build(
            kind=kind,
            audience=resolved_audience,
            source_snapshot_id=workspace.snapshot_id,
            sections=tuple(sections),
            narrative_refs=tuple(narrative_refs),
            metrics=metrics,
        )

    def _narrative_section(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
    ) -> tuple[dict[str, Any], list[str]]:
        engine = get_narrative_engine(project_root=self._root)
        refs = [PC02_NARRATIVE_REF, PC02_EXECUTIVE_SUMMARY]
        try:
            narrative = engine.executive_summary(workspace, intelligence=intelligence)
            return (
                {
                    "id": "executive_narrative",
                    "title": "Executive Narrative",
                    "body": narrative.to_dict(),
                    "evidence_refs": list(narrative.facts),
                    "source": PC02_NARRATIVE_REF,
                    "guardrail_fallback": False,
                },
                refs,
            )
        except GuardrailRejection:
            fallback = _deterministic_narrative_table(workspace, intelligence)
            refs.append("guardrail_fallback")
            return fallback, refs

    def _metrics(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
        by_type: dict[str, KnowledgeObject],
    ) -> dict[str, Any]:
        repo = workspace.repository_summary
        metric = by_type.get("metric")
        return {
            "repo_id": workspace.repo_id,
            "grade": getattr(repo, "grade", "n/a"),
            "health_score": float(getattr(repo, "overall_score", 0.0)),
            "finding_count": int(getattr(repo, "finding_count", 0)),
            "critical_count": int(getattr(repo, "critical_count", 0)),
            "high_count": int(getattr(repo, "high_count", 0)),
            "risk_score": intelligence.risk.risk_delta.get("risk_score", 0)
            if hasattr(intelligence.risk, "risk_delta")
            else 0,
            "metric_object_id": metric.object_id if metric else "",
        }
