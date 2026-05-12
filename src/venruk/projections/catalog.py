"""Widget catalog — typed widgets per dashboard tab."""
from __future__ import annotations

from venruk.projections.models import WidgetType

# tab_id -> ordered widget specs (type, id)
TAB_WIDGET_CATALOG: dict[str, tuple[tuple[WidgetType, str], ...]] = {
    "overview": (
        (WidgetType.KPI, "cto_score"),
        (WidgetType.KPI, "health_status"),
        (WidgetType.RISK, "risk"),
        (WidgetType.SUMMARY, "portfolio"),
        (WidgetType.KPI, "fleet_size"),
    ),
    "engineering": (
        (WidgetType.KPI, "findings"),
        (WidgetType.RECOMMENDATION, "recommendations"),
        (WidgetType.SUMMARY, "review_status"),
        (WidgetType.KPI, "approval_required"),
        (WidgetType.TREND, "engineering_momentum"),
    ),
    "security": (
        (WidgetType.KPI, "critical"),
        (WidgetType.KPI, "high"),
        (WidgetType.KPI, "blocked"),
        (WidgetType.KPI, "findings"),
        (WidgetType.SUMMARY, "reachability"),
        (WidgetType.RISK, "risk_classification"),
    ),
    "architecture": (
        (WidgetType.KPI, "specialist_runs"),
        (WidgetType.KPI, "policy_evaluations"),
        (WidgetType.KPI, "rule_packs"),
        (WidgetType.SUMMARY, "architecture_summary"),
    ),
    "technical_debt": (
        (WidgetType.KPI, "findings"),
        (WidgetType.CHART, "debt_by_severity"),
        (WidgetType.TREND, "technical_debt"),
        (WidgetType.SUMMARY, "technical_debt_summary"),
    ),
    "repository": (
        (WidgetType.SUMMARY, "repo_id"),
        (WidgetType.KPI, "grade"),
        (WidgetType.KPI, "score"),
        (WidgetType.SUMMARY, "health"),
    ),
    "workflow": (
        (WidgetType.RECOMMENDATION, "decision_queue"),
        (WidgetType.RISK, "top_risks"),
        (WidgetType.TIMELINE, "review_timeline"),
    ),
    "benchmarks": (
        (WidgetType.TREND, "risk_trends"),
        (WidgetType.CHART, "architecture_trend"),
        (WidgetType.KPI, "benchmark_score"),
    ),
    "ai": (
        (WidgetType.SUMMARY, "executive_summary"),
        (WidgetType.RECOMMENDATION, "sprint_recommendations"),
    ),
    "insights": (
        (WidgetType.TREND, "risk_trends"),
        (WidgetType.TREND, "momentum"),
        (WidgetType.TABLE, "top_risks"),
    ),
}


def catalog_for_tab(tab_id: str) -> tuple[tuple[WidgetType, str], ...]:
    return TAB_WIDGET_CATALOG.get(tab_id, ())
