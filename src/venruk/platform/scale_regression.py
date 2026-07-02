"""P6-5 — performance regression evidence builder."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any


def build_scale_regression_report(
    *,
    gates: tuple[dict[str, Any], ...],
) -> dict[str, Any]:
    passed = all(gate.get("gate_pass", False) for gate in gates)
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-5",
        "gates": list(gates),
        "status": "passed" if passed else "failed",
    }
