"""P6-16 — VDS rollout audit across 2031 workspace modes."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

MODES_2031 = (
    "provenance",
    "remediation",
    "threats",
    "memory",
    "organization",
    "policies",
    "conversation",
)

REQUIRED_VDS_COMPONENTS = (
    "EvidenceBadge.tsx",
    "ConfidenceBadge.tsx",
    "TrustBadge.tsx",
    "SeverityBadge.tsx",
)

MODE_API_ROUTES: dict[str, str] = {
    "provenance": "/v1/api/workspace/provenance",
    "remediation": "/v1/api/remediation/queue",
    "threats": "/v1/api/threats/alerts",
    "memory": "/v1/api/memory/recall",
    "organization": "/v1/api/organization/health",
    "policies": "/v1/api/policies",
    "conversation": "/v1/api/conversation/ask",
}


def audit_vds_rollout(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    root = Path(repo_root or ".")
    vds_components = root / "src" / "venruk" / "dashboard" / "web" / "src" / "vds" / "components"
    v1_routes = (root / "src" / "venruk" / "dashboard" / "v1_routes.py").read_text(encoding="utf-8")

    components: dict[str, bool] = {}
    for name in REQUIRED_VDS_COMPONENTS:
        components[name] = (vds_components / name).is_file()

    modes: dict[str, dict[str, Any]] = {}
    for mode_id in MODES_2031:
        route = MODE_API_ROUTES.get(mode_id, "")
        modes[mode_id] = {
            "route_declared": route in v1_routes if route else mode_id in v1_routes,
            "vds_required": True,
            "evidence_badge_required": True,
        }

    passed = all(components.values()) and all(item["route_declared"] for item in modes.values())
    return {
        "schema": "vds-rollout-audit/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-16",
        "components": components,
        "modes_2031": modes,
        "mode_count": len(modes),
        "status": "passed" if passed else "failed",
    }
