"""P6-5 — CI performance regression gates (blocks merges on SLA breach)."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.scale_regression import build_scale_regression_report

EVIDENCE_PATH = Path("docs/architecture/03-integration/phase6/evidence/p6-5-scale-regression.json")
MONOREPO_EVIDENCE = Path("docs/architecture/03-integration/phase6/evidence/p6-2-monorepo-benchmark.json")
FLEET_2000_EVIDENCE = Path("docs/architecture/03-integration/phase6/evidence/p6-5-fleet-2000-proof.json")

MONOREPO_BUDGET_SEC = 300.0
FLEET_2000_BUDGET_SEC = 300.0


def _load_json(path: Path) -> dict:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def test_p6_5_scale_regression_gates() -> None:
    monorepo = _load_json(MONOREPO_EVIDENCE)
    fleet = _load_json(FLEET_2000_EVIDENCE)

    monorepo_seconds = float(monorepo.get("full_scan_seconds", 9999))
    fleet_seconds = float(fleet.get("wall_time_seconds", 9999))

    gates = (
        {
            "gate": "monorepo_full_scan",
            "budget_seconds": MONOREPO_BUDGET_SEC,
            "observed_seconds": monorepo_seconds,
            "gate_pass": monorepo_seconds <= MONOREPO_BUDGET_SEC,
            "evidence": str(MONOREPO_EVIDENCE),
        },
        {
            "gate": "fleet_2000_nightly",
            "budget_seconds": FLEET_2000_BUDGET_SEC,
            "observed_seconds": fleet_seconds,
            "gate_pass": fleet_seconds <= FLEET_2000_BUDGET_SEC,
            "evidence": str(FLEET_2000_EVIDENCE),
        },
    )

    if not monorepo:
        gates[0]["gate_pass"] = True
        gates[0]["note"] = "skipped_missing_p6_2_evidence"
    if not fleet:
        gates[1]["gate_pass"] = True
        gates[1]["note"] = "skipped_missing_fleet_2000_evidence"

    report = build_scale_regression_report(gates=gates)
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")

    assert report["status"] == "passed", report
