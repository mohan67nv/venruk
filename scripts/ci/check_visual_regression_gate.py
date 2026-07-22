#!/usr/bin/env python3
"""P-10 Wave 2 — visual regression baseline CI gate stub."""

from __future__ import annotations

import sys
from pathlib import Path

from venruk.product.launch.visual_regression import assess_visual_regression_gate


def main() -> int:
    result = assess_visual_regression_gate(Path("."))
    verification = result["verification"]
    if not result["baseline_gate_pass"]:
        missing = verification.get("missing_assets", [])
        print(
            f"Visual regression baseline gate FAILED: "
            f"{verification['baselines_present']}/{verification['baselines_total']} PNGs present",
            file=sys.stderr,
        )
        for path in missing[:5]:
            print(f"  missing: {path}", file=sys.stderr)
        if len(missing) > 5:
            print(f"  ... and {len(missing) - 5} more", file=sys.stderr)
        return 1

    print(
        "Visual regression baseline gate OK: "
        f"{verification['baselines_present']}/{verification['baselines_total']} mock PNGs "
        f"(pixel diff stub — {result['pixel_diff_note']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
