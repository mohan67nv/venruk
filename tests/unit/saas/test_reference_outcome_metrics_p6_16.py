"""P6-16 — reference customer outcome metrics."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from venruk.saas.reference_outcome_metrics import reference_outcome_metrics, verify_benchmark_widget_live


def test_reference_outcome_metrics_design_partner() -> None:
    doc = Path("docs/enterprise/REFERENCE_OUTCOME_METRICS.md")
    assert doc.is_file()

    metrics = reference_outcome_metrics(partner_id="design-partner-a")
    assert metrics["status"] == "passed"
    assert len(metrics["metrics"]) >= 3
    pr_metric = next(item for item in metrics["metrics"] if item["metric"] == "pr_review_minutes")
    assert pr_metric["improvement_pct"] == pytest.approx(-31.11, abs=0.2)

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-16-reference-outcome-metrics.json")
    out.write_text(json.dumps(metrics, indent=2), encoding="utf-8")


def test_benchmark_widget_live_for_design_partner(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    result = verify_benchmark_widget_live(project_root=root)
    assert result["status"] == "passed"
    assert result["widget_live"] is True
    assert "Repos like yours improved" in result["headline"]

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-16-outcome-benchmark-widget.json")
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
