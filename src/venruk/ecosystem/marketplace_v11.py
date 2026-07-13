"""P6-16 — Marketplace v1.1 GA partner connectors."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

MARKETPLACE_VERSION = "1.1"
GA_CONNECTORS = frozenset({"slack", "pagerduty"})
PARTNER_CONNECTORS = frozenset({"slack", "pagerduty", "jira", "backstage"})


def enrich_connector_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Attach v1.1 GA metadata to connector API payloads."""
    plugin_id = str(payload.get("plugin_id", ""))
    enriched = dict(payload)
    enriched["marketplace_version"] = MARKETPLACE_VERSION
    enriched["partner_tier"] = "partner" if plugin_id in PARTNER_CONNECTORS else "platform"
    if plugin_id in GA_CONNECTORS:
        enriched["ga_status"] = "ga"
        enriched["ga_since"] = "2026-07-01T00:00:00+00:00"
    else:
        enriched["ga_status"] = "certified"
        enriched["ga_since"] = ""
    return enriched


def build_marketplace_v11_report(*, connectors: list[dict[str, Any]]) -> dict[str, Any]:
    ga = [item for item in connectors if item.get("ga_status") == "ga"]
    return {
        "schema": "marketplace-v11/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-16",
        "marketplace_version": MARKETPLACE_VERSION,
        "ga_connectors": [item["plugin_id"] for item in ga],
        "ga_count": len(ga),
        "required_ga": sorted(GA_CONNECTORS),
        "status": "passed" if GA_CONNECTORS.issubset({item["plugin_id"] for item in ga}) else "failed",
    }
