"""ENG-0301 — Engineering Context Engine facade (Sprint 4)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.copilot.context.repository import load_repository_context
from venruk.intelligence.services.bundle import IntelligenceBundle
from venruk.reasoning.result import ReasoningResult
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class EngineeringContext:
    """Experience-layer context snapshot for composition and search."""

    workspace_id: str
    scan_id: str
    repo_id: str
    finding_count: int
    critical_count: int
    recommendation_count: int
    decision_count: int
    repository: dict[str, Any]
    reasoning_trace_id: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "workspace_id": self.workspace_id,
            "scan_id": self.scan_id,
            "repo_id": self.repo_id,
            "finding_count": self.finding_count,
            "critical_count": self.critical_count,
            "recommendation_count": self.recommendation_count,
            "decision_count": self.decision_count,
            "repository": self.repository,
            "reasoning_trace_id": self.reasoning_trace_id,
            "schema": "engineering_context/1.0",
        }


class EngineeringContextEngine:
    """Builds experience context from workspace + intelligence + reasoning."""

    def build(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
        reasoning: ReasoningResult | None = None,
    ) -> EngineeringContext:
        repo = workspace.repository_summary
        platform_stub = type(
            "PlatformStub",
            (),
            {
                "repository_summary": repo,
                "findings": workspace.findings,
                "recommendations": workspace.recommendations,
            },
        )()
        repo_ctx = load_repository_context(platform_stub)
        return EngineeringContext(
            workspace_id=workspace.workspace_id or workspace.snapshot_id,
            scan_id=repo.scan_id,
            repo_id=repo.repo_id,
            finding_count=repo.finding_count,
            critical_count=repo.critical_count,
            recommendation_count=len(workspace.recommendations),
            decision_count=len(reasoning.scored_decisions) if reasoning else 0,
            repository=repo_ctx,
            reasoning_trace_id=reasoning.trace_id if reasoning else "",
        )
