"""MRP-10 / P5-S1 — API latency baselines."""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable


def percentile(values: list[float], p: int) -> float:
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    idx = int(len(sorted_vals) * p / 100)
    return sorted_vals[min(idx, len(sorted_vals) - 1)]


def measure_latency(fn: Callable[[], object], n: int) -> list[float]:
    latencies: list[float] = []
    for _ in range(n):
        t0 = time.monotonic()
        fn()
        latencies.append((time.monotonic() - t0) * 1000)
    return latencies


def test_api_health_and_scan_latency_under_slo(monkeypatch, tmp_path: Path) -> None:
    """P5-S1 gate: /health p99 < 50ms; /scans/latest p95 < 250ms (solo auth, empty store)."""
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    root = tmp_path / "repo"
    root.mkdir()
    from venruk.store._filesystem import FilesystemStore

    FilesystemStore.init(root)

    from fastapi.testclient import TestClient
    from venruk.api.server import create_api_app

    client = TestClient(create_api_app())
    headers = {"X-Venruk-Subject": "dev", "X-Venruk-Roles": "admin"}

    health_latencies = measure_latency(lambda: client.get("/health"), n=30)
    health_p99 = percentile(health_latencies, 99)
    assert health_p99 < 50, f"/health p99={health_p99:.1f}ms exceeds 50ms"

    scan_latencies = measure_latency(
        lambda: client.get("/scans/latest", params={"project_root": str(root)}, headers=headers),
        n=20,
    )
    scan_p95 = percentile(scan_latencies, 95)
    assert scan_p95 < 250, f"/scans/latest p95={scan_p95:.1f}ms exceeds 250ms"

    report = {
        "generated_at": "2026-07-01T00:00:00+00:00",
        "concurrency": 1,
        "endpoints": {
            "/health": {"p50": percentile(health_latencies, 50), "p95": percentile(health_latencies, 95), "p99": health_p99},
            "/scans/latest": {"p50": percentile(scan_latencies, 50), "p95": scan_p95, "p99": percentile(scan_latencies, 99)},
        },
    }
    evidence_dir = Path("docs/platform_qualification/PQP-5/evidence/latency")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "API_LATENCY_MRP10.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
