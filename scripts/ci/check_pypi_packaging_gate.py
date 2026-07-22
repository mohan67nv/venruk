#!/usr/bin/env python3
"""P-10 Wave 3 — PyPI packaging proof CI gate stub."""

from __future__ import annotations

import sys
from pathlib import Path

from venruk.product.launch.pypi_packaging import assess_pypi_packaging_gate


def main() -> int:
    result = assess_pypi_packaging_gate(Path("."))
    if not result["packaging_proof_gate_pass"]:
        proof = result["packaging_proof"]
        stranger = result["stranger_install"]
        print(
            f"PyPI packaging proof gate FAILED: proof {proof['passed']}/{proof['total']}, "
            f"stranger {stranger['automated_passed']}/{stranger['automated_total']}",
            file=sys.stderr,
        )
        return 1

    state = result["packaging_state"]
    print(
        "PyPI packaging proof gate OK: "
        f"artifacts verified; classifier={state['current_classifier']!r} "
        f"(GA target pending: {not state['classifier_ga_ready']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
