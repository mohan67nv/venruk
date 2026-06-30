"""FND6 — stubs: engineering memory, business impact, forecasting, feedback loop, AI brief."""
from __future__ import annotations

import asyncio
import time
from pathlib import Path

import pytest

from venruk.intelligence.brief import (
    AIAugmentedBriefProvider,
    BriefResult,
    DeterministicBriefProvider,
)
from venruk.intelligence.business_impact import (
    BusinessImpact,
    ExposureLevel,
    estimate_business_impact,
)
from venruk.intelligence.engineering_memory import (
    EngineeringMemoryQuery,
    EngineeringMemoryStore,
)
from venruk.intelligence.forecasting import TrendForecast, forecast_metric
from venruk.platform.feedback import FeedbackRecord, FindingFeedback
from venruk.workspace import create_workspace


def test_engineering_memory_store_stub_no_raise() -> None:
    """EngineeringMemoryStore.add_memory is a no-op stub (Gen5)."""
    store = EngineeringMemoryStore()
    asyncio.run(store.add_memory("f-1", "dismissed", "looks like FP", "alice"))


def test_engineering_memory_query_stub_returns_none() -> None:
    """EngineeringMemoryQuery.recall returns None until Gen5."""
    query = EngineeringMemoryQuery()
    result = asyncio.run(query.recall("fingerprint-abc"))
    assert result is None


def test_business_impact_critical_reachable() -> None:
    """Critical reachable finding → HIGH exposure."""
    impact = estimate_business_impact(
        "f-crit",
        severity="critical",
        is_reachable=True,
        module_context="PaymentService",
    )
    assert impact.exposure_level == ExposureLevel.CRITICAL  # Y34: reachable+critical → CRITICAL
    assert "reachable" in impact.context       # Y34: renamed blast_radius_context → context
    assert impact.fix_roi_score > 1.0          # Y34: renamed fix_roi_estimate → fix_roi_score
    assert impact.methodology == "heuristic-v1"


def test_business_impact_low_severity() -> None:
    """Low severity finding → LOW exposure."""
    impact = estimate_business_impact("f-low", severity="low", is_reachable=False)
    assert impact.exposure_level == ExposureLevel.LOW


def test_forecast_improving_trend() -> None:
    """Falling values with target → improving direction + days_to_target label."""
    history = [100.0 - i * 3.0 for i in range(20)]
    forecast = forecast_metric("debt_score", history, target_value=0.0, lower_is_better=True)
    assert forecast.trend_direction == "improving"
    assert forecast.days_to_target is not None
    assert "At current pace" in forecast.days_to_target_label
    assert forecast.methodology == "linear-regression-v1"


def test_forecast_stable_trend() -> None:
    """Constant history → stable direction."""
    history = [50.0] * 15
    forecast = forecast_metric("score", history)
    assert forecast.trend_direction == "stable"
    assert forecast.confidence == "medium"


def test_forecast_degrading_trend() -> None:
    """Rising values when lower_is_better → degrading."""
    history = [10.0 + i * 2.0 for i in range(10)]
    forecast = forecast_metric("tech_debt", history, lower_is_better=True)
    assert forecast.trend_direction == "degrading"


def test_forecast_to_dict_shape() -> None:
    forecast = forecast_metric("critical_findings", [5.0, 4.5, 4.0, 3.5])
    d = forecast.to_dict()
    assert {"metric", "current_value", "projected_30d", "trend_direction", "days_to_target"} <= set(d)


def test_feedback_loop_records_and_replays(tmp_path: Path) -> None:
    """FindingFeedback appends records and replay returns them."""
    feedback = FindingFeedback(tmp_path)
    asyncio.run(
        feedback.record(
            "f-001",
            "fixed",
            "alice",
            "patched in PR #42",
            recommendation_rank=1,
            time_to_action_hours=2.5,
        )
    )
    asyncio.run(
        feedback.record(
            "f-002",
            "marked_fp",
            "bob",
            "not reachable",
            recommendation_rank=3,
            time_to_action_hours=0.25,
        )
    )
    records = feedback.replay()
    assert len(records) == 2
    assert records[0].action == "fixed"
    assert records[1].action == "marked_fp"
    log_path = tmp_path / ".venruk" / "store" / "feedback.jsonl"
    assert log_path.exists()


def test_deterministic_brief_provider_generates(tmp_path: Path) -> None:
    """DeterministicBriefProvider always returns a valid BriefResult."""
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    provider = DeterministicBriefProvider()
    result = asyncio.run(provider.generate(ws, "developer"))
    assert isinstance(result, BriefResult)
    assert result.generated_by == "DeterministicBriefProvider"
    assert result.model_id is None
    assert len(result.sections) >= 1
    d = result.to_dict()
    assert "sections" in d and "profile" in d


def test_ai_brief_provider_raises_not_implemented(tmp_path: Path) -> None:
    """AIAugmentedBriefProvider raises NotImplementedError until Gen6."""
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    provider = AIAugmentedBriefProvider()
    with pytest.raises(NotImplementedError, match="Gen6"):
        asyncio.run(provider.generate(ws, "developer"))


def test_fnd6_gate_forecast_shows_days_to_target() -> None:
    """Gate: Forecasting shows 'At current pace, target in N days.'"""
    history = [200.0 - i * 5.0 for i in range(25)]
    forecast = forecast_metric("critical_count", history, target_value=0.0, lower_is_better=True)
    assert forecast.days_to_target is not None
    label = forecast.days_to_target_label
    assert "At current pace, target in" in label
    assert "days" in label
