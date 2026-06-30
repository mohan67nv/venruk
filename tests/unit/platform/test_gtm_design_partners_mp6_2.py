"""MP6-2 — design partner GTM scale-out."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.gtm_scale_out import (
    DESIGN_PARTNER_TARGET,
    design_partner_registry,
    verify_design_partner_scale,
)


def test_design_partner_scale_out() -> None:
    partners = design_partner_registry(repo_root=Path("."))
    report = verify_design_partner_scale(repo_root=Path("."))

    assert len(partners) >= DESIGN_PARTNER_TARGET
    assert report["status"] == "passed"
    assert report["registered_partners"] >= DESIGN_PARTNER_TARGET
    assert report["live_outcome_metrics"] >= 1

    out = Path("docs/architecture/03-integration/post_phase6/evidence/mp6-2-design-partners.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
