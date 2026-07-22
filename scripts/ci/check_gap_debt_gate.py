#!/usr/bin/env python3
"""P-10 Wave 5 — gap matrix closure + P0 debt register CI gate."""

from __future__ import annotations

import sys
from pathlib import Path

from venruk.product.launch.gap_closure import assess_gap_debt_gate


def main() -> int:
    result = assess_gap_debt_gate(Path("."))
    if not result["gap_debt_gate_pass"]:
        gap = result["gap_matrix_closure"]
        debt = result["p0_debt_register"]
        print(
            f"Gap/debt gate FAILED: gap {gap['passed']}/{gap['total']}, "
            f"P0 open={debt['p0_open_count']}, evidence_ok={debt['resolved_evidence_ok']}",
            file=sys.stderr,
        )
        return 1

    print(
        "Gap/debt gate OK: "
        f"gap closure {result['gap_matrix_closure']['passed']}/{result['gap_matrix_closure']['total']}, "
        f"P0 open={result['p0_debt_register']['p0_open_count']}, "
        f"P1 deferred={result['p0_debt_register']['p1_deferred_count']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
