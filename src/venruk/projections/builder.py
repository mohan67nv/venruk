"""Projection layer — View DTOs, widgets, and builder (presentation only)."""
from __future__ import annotations

from enum import Enum
from typing import Any

from venruk.projections.models import ViewDTO, ViewKind, WidgetDTO, WidgetType
from venruk.intelligence.services.bundle import IntelligenceBundle
from venruk.workspace.models import (
    EngineeringWorkspace,
    FleetStatistics,
    HealthSnapshot,
    PortfolioSnapshot,
    RepositorySummary,
)
from venruk.workflow.models import Review


class Density(str, Enum):
    SUMMARY = "summary"
    STANDARD = "standard"
    FORENSIC = "forensic"


class ProjectionBuilder:
    """Transform workspace + intelligence → typed View DTOs (derived, never persisted)."""

    def build(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
        kind: ViewKind,
        *,
        density: Density = Density.STANDARD,
    ) -> ViewDTO:
        builders = {
            ViewKind.EXECUTIVE: self._executive,
            ViewKind.ENGINEERING: self._engineering,
            ViewKind.SECURITY: self._security,
            ViewKind.PLATFORM: self._platform,
            ViewKind.FLEET: self._fleet,
            ViewKind.REPOSITORY: self._repository,
            ViewKind.TRENDS: self._trends,
            ViewKind.BENCHMARKS: self._benchmarks,
            ViewKind.COMPLIANCE: self._compliance,
            ViewKind.POLICY: self._policy,
            ViewKind.PULL_REQUEST: self._pull_request,
        }
        fn = builders.get(kind, self._repository)
        return fn(workspace, intelligence, density=density)

    def build_all(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
        *,
        density: Density = Density.STANDARD,
    ) -> tuple[ViewDTO, ...]:
        return tuple(
            self.build(workspace, intelligence, kind, density=density)
            for kind in ViewKind
        )

    def _executive(
        self,
        ws: EngineeringWorkspace,
        intel: IntelligenceBundle,
        *,
        density: Density,
    ) -> ViewDTO:
        repo = ws.repository_summary
        widgets = [
            WidgetDTO(WidgetType.KPI, "cto_score", {"score": repo.overall_score, "grade": repo.grade}),
            WidgetDTO(WidgetType.KPI, "health_status", {"status": ws.health.status}),
            WidgetDTO(WidgetType.RISK, "risk", {"classification": ws.health.risk_classification}),
        ]
        if ws.portfolio:
            widgets.append(
                WidgetDTO(
                    WidgetType.SUMMARY,
                    "portfolio",
                    {
                        "total_repositories": ws.portfolio.total_repositories,
                        "active": ws.portfolio.active_repositories,
                    },
                )
            )
        if ws.fleet:
            widgets.append(
                WidgetDTO(WidgetType.KPI, "fleet_size", {"repositories": ws.fleet.repository_count})
            )
        return ViewDTO(ViewKind.EXECUTIVE, "Executive Dashboard", tuple(widgets), density.value)

    def _engineering(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        repo = ws.repository_summary
        review = ws.review
        return ViewDTO(
            ViewKind.ENGINEERING,
            "Engineering Dashboard",
            (
                WidgetDTO(WidgetType.KPI, "findings", {"count": repo.finding_count}),
                WidgetDTO(
                    WidgetType.RECOMMENDATION,
                    "recommendations",
                    intel.recommendations.decision_queue,
                ),
                WidgetDTO(
                    WidgetType.SUMMARY,
                    "review_status",
                    {"status": review.status.value if review else "none"},
                ),
                WidgetDTO(WidgetType.KPI, "approval_required", {"count": ws.health.approval_required}),
                WidgetDTO(
                    WidgetType.TREND,
                    "engineering_momentum",
                    intel.engineering.engineering_momentum,
                ),
            ),
            density.value,
        )

    def _security(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        repo = ws.repository_summary
        return ViewDTO(
            ViewKind.SECURITY,
            "Security Dashboard",
            (
                WidgetDTO(WidgetType.KPI, "critical", {"count": repo.critical_count}),
                WidgetDTO(WidgetType.KPI, "high", {"count": repo.high_count}),
                WidgetDTO(WidgetType.KPI, "blocked", {"count": ws.health.blocked_recommendations}),
                WidgetDTO(WidgetType.KPI, "findings", {"count": len(ws.findings)}),
                WidgetDTO(
                    WidgetType.SUMMARY,
                    "reachability",
                    intel.risk.reachability_summary,
                ),
            ),
            density.value,
        )

    def _platform(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        widgets: list[WidgetDTO] = [
            WidgetDTO(
                WidgetType.RECOMMENDATION,
                "recommendations",
                {"count": len(ws.recommendations)},
            )
        ]
        if ws.fleet:
            widgets.extend(
                [
                    WidgetDTO(WidgetType.KPI, "specialist_runs", {"count": ws.fleet.specialist_runs}),
                    WidgetDTO(WidgetType.KPI, "policy_evaluations", {"count": ws.fleet.policy_evaluations}),
                    WidgetDTO(WidgetType.KPI, "rule_packs", {"count": ws.fleet.rule_pack_count}),
                ]
            )
        return ViewDTO(ViewKind.PLATFORM, "Platform Dashboard", tuple(widgets), density.value)

    def _fleet(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        widgets: list[WidgetDTO] = []
        if ws.fleet:
            f = ws.fleet
            widgets = [
                WidgetDTO(WidgetType.KPI, "repositories", {"count": f.repository_count}),
                WidgetDTO(WidgetType.KPI, "active", {"count": f.active_repositories}),
                WidgetDTO(WidgetType.KPI, "stale", {"count": f.stale_repositories}),
                WidgetDTO(WidgetType.TREND, "recommendation_trends", {"count": f.recommendation_count}),
            ]
        return ViewDTO(ViewKind.FLEET, "Fleet Dashboard", tuple(widgets), density.value)

    def _repository(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        repo = ws.repository_summary
        return ViewDTO(
            ViewKind.REPOSITORY,
            "Repository Dashboard",
            (
                WidgetDTO(WidgetType.SUMMARY, "repo_id", {"id": repo.repo_id}),
                WidgetDTO(WidgetType.KPI, "grade", {"value": repo.grade}),
                WidgetDTO(WidgetType.KPI, "score", {"value": repo.overall_score}),
                WidgetDTO(WidgetType.SUMMARY, "health", {"status": ws.health.status}),
            ),
            density.value,
        )

    def _trends(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        trends = intel.risk.risk_trends.get("series", [])
        return ViewDTO(
            ViewKind.TRENDS,
            "Trends Dashboard",
            (
                WidgetDTO(WidgetType.TREND, "risk_trends", {"points": trends}),
                WidgetDTO(
                    WidgetType.CHART,
                    "architecture_trend",
                    intel.engineering.architecture_summary,
                ),
            ),
            density.value,
        )

    def _benchmarks(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        trends = intel.risk.risk_trends.get("series", [])
        return ViewDTO(
            ViewKind.BENCHMARKS,
            "Benchmarks Dashboard",
            (
                WidgetDTO(WidgetType.KPI, "benchmark_score", {"score": ws.repository_summary.overall_score}),
                WidgetDTO(WidgetType.TREND, "benchmark_trends", {"points": trends}),
                WidgetDTO(
                    WidgetType.CHART,
                    "architecture_benchmark",
                    intel.engineering.architecture_summary,
                ),
            ),
            density.value,
        )

    def _compliance(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        return ViewDTO(
            ViewKind.COMPLIANCE,
            "Compliance Dashboard",
            (
                WidgetDTO(WidgetType.TABLE, "policy_results", {"count": len(ws.policy_results)}),
                WidgetDTO(WidgetType.KPI, "blocked", {"count": ws.health.blocked_recommendations}),
            ),
            density.value,
        )

    def _policy(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        return ViewDTO(
            ViewKind.POLICY,
            "Policy Dashboard",
            (
                WidgetDTO(WidgetType.TABLE, "policies", {"count": len(ws.policy_results)}),
                WidgetDTO(WidgetType.KPI, "approval_required", {"count": ws.health.approval_required}),
            ),
            density.value,
        )

    def _pull_request(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        return ViewDTO(
            ViewKind.PULL_REQUEST,
            "Pull Request Context",
            (
                WidgetDTO(WidgetType.RECOMMENDATION, "decision_queue", intel.recommendations.decision_queue),
                WidgetDTO(WidgetType.RISK, "top_risks", intel.risk.top_risks),
            ),
            density.value,
        )
