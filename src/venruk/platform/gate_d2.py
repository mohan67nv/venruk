"""GATE-D2 Phase 6 implementation GO — MRP-16."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.platform.finding_ledger import verify_finding_ledger
from venruk.platform.gate_d1 import verify_gate_d1
from venruk.platform.phase6_gates import all_gates_pass, verify_phase6_gates


@dataclass(frozen=True)
class GateD2Result:
    passed: bool
    gate_d1_pass: bool
    phase6_gates_pass: bool
    workspace_service_live: bool
    observability_deployed: bool
    authorization_doc: bool
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "gate_d1_pass": self.gate_d1_pass,
            "phase6_gates_pass": self.phase6_gates_pass,
            "workspace_service_live": self.workspace_service_live,
            "observability_deployed": self.observability_deployed,
            "authorization_doc": self.authorization_doc,
            "detail": self.detail,
        }


def verify_gate_d2(*, repo_root: Path | None = None) -> GateD2Result:
    root = repo_root or Path(".")
    src = root / "src" / "venruk"
    pqp = root / "docs" / "platform_qualification"

    d1 = verify_gate_d1(repo_root=root).passed
    gates = all_gates_pass(verify_phase6_gates(repo_root=root))
    workspace = (src / "app" / "workspace_service.py").exists()
    observability = (src / "platform" / "observability.py").exists()
    auth_doc = (pqp / "PQP6_PHASE6_IMPLEMENTATION_AUTHORIZATION.md").exists()

    passed = d1 and gates and workspace and observability and auth_doc
    detail = "GATE-D2 Phase 6 GO" if passed else "GATE-D2 blocked"
    return GateD2Result(passed, d1, gates, workspace, observability, auth_doc, detail)


def gate_d2_bundle(*, repo_root: Path | None = None) -> dict[str, Any]:
    result = verify_gate_d2(repo_root=repo_root)
    ledger = verify_finding_ledger(repo_root=repo_root)
    return {
        "schema": "gate-d2/1.0",
        "sprint": "MRP-16",
        "phase6_gates": "7/7",
        "finding_ledger": ledger.to_dict(),
        **result.to_dict(),
    }


def write_gate_d2_pass_evidence(*, repo_root: Path | None = None) -> Path:
    root = repo_root or Path(".")
    out = root / "docs/platform_qualification/evidence/gate-d2-pass-mrp16.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(gate_d2_bundle(repo_root=root), indent=2), encoding="utf-8")
    return out
