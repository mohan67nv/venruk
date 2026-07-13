"""MP6-3 — GTM production readiness (SOC2, billing, trust center)."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.gtm_scale_out import (
    billing_production_readiness,
    build_gtm_scale_out_report,
    soc2_observation_tracker,
    trust_center_checklist,
)


def test_gtm_production_readiness() -> None:
    soc2 = soc2_observation_tracker(repo_root=Path("."))
    billing = billing_production_readiness(repo_root=Path("."))
    trust = trust_center_checklist(repo_root=Path("."))
    report = build_gtm_scale_out_report(repo_root=Path("."))

    assert soc2["status"] == "passed"
    assert billing["status"] == "passed"
    assert trust["status"] == "passed"
    assert report["status"] == "passed"

    out = Path("docs/architecture/03-integration/post_phase6/evidence/mp6-3-gtm-scale-out.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
