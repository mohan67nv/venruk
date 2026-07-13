"""P6-13 — 2031 procurement demo scenario builder."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any


def build_procurement_demo_scenarios() -> tuple[dict[str, Any], ...]:
    """F500 procurement demo — adaptive compose, watch, memory (Business + Enterprise)."""
    return (
        {
            "id": "adaptive-compose",
            "tier": "business",
            "mode": "engineering",
            "endpoint": "/api/composition/metrics",
            "description": "Adaptive workspace composition under 500ms p95",
        },
        {
            "id": "watch-patches",
            "tier": "business",
            "mode": "engineering",
            "endpoint": "/v1/api/workspace/events/patches",
            "description": "Live patch stream under 5s SLO",
        },
        {
            "id": "memory-recall",
            "tier": "enterprise",
            "mode": "security",
            "endpoint": "/v1/api/memory/recall",
            "description": "Engineering memory enrichment on governed findings",
        },
        {
            "id": "threat-intel",
            "tier": "enterprise",
            "mode": "threats",
            "endpoint": "/v1/api/threat/alerts",
            "description": "CVE feed to alert under 60s SLO",
        },
        {
            "id": "marketplace-trust",
            "tier": "enterprise",
            "mode": "platform",
            "endpoint": "/api/marketplace/connectors",
            "description": "Signed connectors with revocation response",
        },
    )


def verify_procurement_demo_readiness(*, project_root: Path | str | None = None) -> dict[str, Any]:
    root = Path(project_root or os.environ.get("VENRUK_PROJECT_ROOT", ".")).resolve()
    scenarios = build_procurement_demo_scenarios()
    business = [s for s in scenarios if s["tier"] == "business"]
    enterprise = [s for s in scenarios if s["tier"] == "enterprise"]
    checks = {
        "project_root_exists": root.exists(),
        "business_scenarios": len(business) >= 2,
        "enterprise_scenarios": len(enterprise) >= 2,
        "adaptive_compose_scenario": any(s["id"] == "adaptive-compose" for s in scenarios),
        "watch_patch_scenario": any(s["id"] == "watch-patches" for s in scenarios),
        "memory_recall_scenario": any(s["id"] == "memory-recall" for s in scenarios),
    }
    passed = all(checks.values())
    return {
        "status": "ok" if passed else "degraded",
        "checks": checks,
        "scenarios": [dict(item) for item in scenarios],
        "demo_commands": [
            "venruk dashboard serve",
            "venruk watch .",
            "curl -H 'X-Venruk-Tier: business' /v1/api/workspace/modes",
            "curl -H 'X-Venruk-Tier: enterprise' /v1/api/memory/recall?fingerprint=demo",
        ],
    }
