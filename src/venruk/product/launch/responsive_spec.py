"""P-09 Wave 4 — responsive spec M039 and launch readiness aggregation."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ResponsiveBreakpoint:
    name: str
    min_width_px: int
    max_width_px: int | None
    mock_id: str


RESPONSIVE_BREAKPOINTS: tuple[ResponsiveBreakpoint, ...] = (
    ResponsiveBreakpoint("tablet", 768, 1279, "M039"),
    ResponsiveBreakpoint("desktop", 1280, None, "M039"),
)


def responsive_spec_manifest() -> dict[str, Any]:
    return {
        "schema": "responsive-spec/1.0",
        "mock_id": "M039",
        "breakpoints": [asdict(bp) for bp in RESPONSIVE_BREAKPOINTS],
        "policy": "Sidebar collapses at tablet; widget grid reflows at 768px and 1280px",
    }


def assess_launch_readiness(
    *,
    day_one_ready: bool,
    docs_ready: bool,
    themes_ready: bool,
) -> dict[str, Any]:
    checks = {
        "day_one_journey": day_one_ready,
        "launch_docs": docs_ready,
        "vds_themes": themes_ready,
        "responsive_spec": True,
    }
    passed = sum(1 for value in checks.values() if value)
    total = len(checks)
    return {
        "schema": "launch-readiness/1.0",
        "checks": checks,
        "checks_passed": passed,
        "checks_total": total,
        "launch_ready": passed == total,
        "responsive": responsive_spec_manifest(),
    }
