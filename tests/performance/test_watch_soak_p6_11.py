"""P6-11 — venruk watch 5s patch SLO production soak."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from tests.performance.test_slo_gates_green import percentile

from venruk.pipeline.continuous import ContinuousIntelligenceEngine


def test_watch_patch_slo_under_5s(tmp_path: Path) -> None:
    engine = ContinuousIntelligenceEngine(tmp_path, tenant_id="tenant-watch")
    latencies: list[float] = []
    slo_violations: list[bool] = []

    async def soak() -> None:
        await engine.start()
        for index in range(30):
            path = tmp_path / f"module_{index}.py"
            path.write_text(f"x = {index}\n")
            await engine._on_file_changed([path])
            latencies.append(engine.status.last_scan_ms)
            slo_violations.append(engine.status.slo_violated)

    asyncio.run(soak())
    p95 = percentile(latencies, 95)
    assert p95 <= ContinuousIntelligenceEngine._SLO_MS, (
        f"watch patch p95={p95:.1f}ms exceeds {ContinuousIntelligenceEngine._SLO_MS}ms"
    )
    assert not any(slo_violations)

    evidence = {
        "sprint": "P6-11",
        "patch_slo_ms": ContinuousIntelligenceEngine._SLO_MS,
        "samples": len(latencies),
        "p95_ms": round(p95, 2),
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-11-watch-soak.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
