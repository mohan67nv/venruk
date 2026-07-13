"""P6-9 — outcome benchmark aggregation and opt-in."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from venruk.saas.benchmark_service import MIN_COHORT_SIZE, OutcomeBenchmarkService
from venruk.saas.benchmark_store import BenchmarkContribution, OutcomeBenchmarkStore
from venruk.saas.control_plane import SaaSControlPlane


def _seed_cohort(store: OutcomeBenchmarkStore, *, count: int = MIN_COHORT_SIZE) -> None:
    rows = [
        BenchmarkContribution(
            cohort_key="python|medium|fintech",
            metric="health_score",
            improvement_pct=10.0 + (index % 5),
            contributed_at="2026-07-01T00:00:00+00:00",
        )
        for index in range(count)
    ]
    store.seed_contributions(rows)


def test_benchmark_opt_in_and_contribute(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    service = OutcomeBenchmarkService(root)

    with pytest.raises(PermissionError):
        service.contribute_outcome(
            tenant_id="tenant-a",
            cohort_key="python|medium|fintech",
            metric="health_score",
            before=60.0,
            after=72.0,
        )

    service.set_opt_in("tenant-a", True)
    result = service.contribute_outcome(
        tenant_id="tenant-a",
        cohort_key="python|medium|fintech",
        metric="health_score",
        before=60.0,
        after=72.0,
    )
    assert result["contributed"] is True
    assert result["improvement_pct"] == pytest.approx(20.0)


def test_peer_improvement_requires_min_cohort(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    service = OutcomeBenchmarkService(root)
    sparse = service.peer_improvement(
        cohort_key="python|medium|fintech",
        metric="health_score",
        your_value=72.0,
    )
    assert sparse["available"] is False
    assert sparse["peer_count"] == 0

    _seed_cohort(OutcomeBenchmarkStore(root))
    peer = service.peer_improvement(
        cohort_key="python|medium|fintech",
        metric="health_score",
        your_value=72.0,
    )
    assert peer["available"] is True
    assert peer["peer_count"] >= MIN_COHORT_SIZE
    assert "Repos like yours improved" in peer["headline"]


def test_control_plane_benchmark_production_path(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    plane = SaaSControlPlane()
    plane.provision("tenant-a", "Tenant A")
    _seed_cohort(OutcomeBenchmarkStore(root))

    metric = plane.benchmark(
        "health_score",
        74.0,
        tenant_id="tenant-a",
        cohort_key="python|medium|fintech",
        project_root=root,
    )
    assert metric.sample_size >= MIN_COHORT_SIZE
    assert metric.improvement_pct > 0
    assert "Repos like yours improved" in metric.headline

    evidence = {
        "sprint": "P6-9",
        "metric": metric.metric,
        "sample_size": metric.sample_size,
        "improvement_pct": metric.improvement_pct,
        "cohort_key": metric.cohort_key,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-9-outcome-benchmark.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
