"""MP6-4 — combined post-Phase-6 maintenance + GTM sign-off."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.gtm_scale_out import build_post_phase6_signoff


def test_post_phase6_combined_signoff() -> None:
    signoff_doc = Path("docs/architecture/03-integration/post_phase6/POST_PHASE6_GTM_SIGNOFF.md")
    assert signoff_doc.is_file()

    report = build_post_phase6_signoff(repo_root=Path("."))
    assert report["status"] == "passed"
    assert report["certification"] == "PASS"
    assert report["maintenance_gate"] == "passed"
    assert report["gtm_scale_out"] == "passed"
    assert report["design_partners_registered"] >= 3

    out = Path("docs/architecture/03-integration/post_phase6/evidence/mp6-4-signoff.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
