#!/usr/bin/env python3
"""P-10 Wave 4 — release playbook + PV-05 CI gate stub."""

from __future__ import annotations

import sys
from pathlib import Path

from venruk.product.launch.release_playbook import assess_release_playbook_gate


def main() -> int:
    result = assess_release_playbook_gate(Path("."))
    if not result["release_playbook_gate_pass"]:
        playbook = result["playbook_evidence"]
        pv05 = result["pv05_local_cloud"]
        print(
            f"Release playbook gate FAILED: playbook {playbook['passed']}/{playbook['total']}, "
            f"PV-05 {pv05['passed']}/{pv05['total']}",
            file=sys.stderr,
        )
        return 1

    print(
        "Release playbook gate OK: "
        f"playbook {result['playbook_evidence']['passed']}/{result['playbook_evidence']['total']}, "
        f"PV-05 {result['pv05_local_cloud']['passed']}/{result['pv05_local_cloud']['total']} "
        f"(manual sign-offs remaining: {result['manual_signoffs_remaining']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
