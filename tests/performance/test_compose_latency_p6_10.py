"""P6-10 — adaptive composition latency gate (Business tier p95 < 500ms)."""
from __future__ import annotations

import json
import time
from pathlib import Path

from tests.performance.test_slo_gates_green import measure_latency, percentile


def test_adaptive_compose_p95_under_500ms(tmp_path: Path) -> None:
    from venruk.app.face_service import FaceService
    from venruk.platform.tier_gate import TenantConfig, Tier
    from venruk.workspace import create_workspace

    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    workspace = create_workspace(root, persist=False, notify_runtime=False)
    service = FaceService()
    tenant = TenantConfig(tenant_id="bench", tier=Tier.BUSINESS)

    def compose_once() -> None:
        service.render_view_with_cache_status(
            workspace,
            "engineering",
            use_cache=False,
            tenant_config=tenant,
        )

    latencies = measure_latency(compose_once, n=20)
    p95 = percentile(latencies, 95)
    assert p95 < 500, f"SLO breach: adaptive compose p95={p95:.1f}ms (limit 500ms)"

    evidence = {
        "sprint": "P6-10",
        "compose_p95_ms": round(p95, 2),
        "budget_ms": 500,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-10-composition-metrics.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
