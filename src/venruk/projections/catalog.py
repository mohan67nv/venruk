"""Widget catalog — typed widgets per Face mode tab."""
from __future__ import annotations

from venruk.projections.models import WidgetType

# mode_id -> ordered widget specs (type, builder_id)
TAB_WIDGET_CATALOG: dict[str, tuple[tuple[WidgetType, str], ...]] = {
    "engineering": (
        (WidgetType.KPI, "findings"),
        (WidgetType.RECOMMENDATION, "recommendations"),
        (WidgetType.SUMMARY, "review_status"),
        (WidgetType.KPI, "approval_required"),
        (WidgetType.TREND, "engineering_momentum"),
    ),
    "executive": (
        (WidgetType.KPI, "cto_score"),
        (WidgetType.KPI, "health_status"),
        (WidgetType.RISK, "risk"),
        (WidgetType.SUMMARY, "portfolio"),
        (WidgetType.KPI, "fleet_size"),
    ),
    "security": (
        (WidgetType.KPI, "critical"),
        (WidgetType.KPI, "high"),
        (WidgetType.KPI, "blocked"),
        (WidgetType.KPI, "findings"),
        (WidgetType.SUMMARY, "reachability"),
        (WidgetType.RISK, "risk_classification"),
    ),
    "platform": (
        (WidgetType.KPI, "specialist_runs"),
        (WidgetType.KPI, "policy_evaluations"),
        (WidgetType.KPI, "rule_packs"),
        (WidgetType.RECOMMENDATION, "recommendations"),
    ),
    "fleet": (
        (WidgetType.KPI, "repositories"),
        (WidgetType.KPI, "active"),
        (WidgetType.KPI, "stale"),
        (WidgetType.TREND, "recommendation_trends"),
    ),
    "repository": (
        (WidgetType.SUMMARY, "repo_id"),
        (WidgetType.KPI, "grade"),
        (WidgetType.KPI, "score"),
        (WidgetType.SUMMARY, "health"),
    ),
    "compliance": (
        (WidgetType.TABLE, "policy_results"),
        (WidgetType.KPI, "blocked"),
    ),
    "workflow": (
        (WidgetType.KPI, "pr_cycle"),
        (WidgetType.KPI, "reviewer_load"),
        (WidgetType.KPI, "pipeline_health"),
        (WidgetType.KPI, "lead_time"),
        (WidgetType.KPI, "mttr"),
        (WidgetType.TREND, "momentum"),
        (WidgetType.KPI, "milestone_progress"),
    ),
    "trends": (
        (WidgetType.TREND, "risk_trends"),
        (WidgetType.CHART, "architecture_trend"),
    ),
    "benchmarks": (
        (WidgetType.KPI, "benchmark_score"),
        (WidgetType.TREND, "benchmark_trends"),
        (WidgetType.CHART, "architecture_benchmark"),
    ),
}


def catalog_for_tab(tab_id: str) -> tuple[tuple[WidgetType, str], ...]:
    return TAB_WIDGET_CATALOG.get(tab_id, ())
