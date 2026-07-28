"""ENG-0007 — IntelligenceBundle public contract."""
from __future__ import annotations

from typing import Any

INTELLIGENCE_BUNDLE_SCHEMA_VERSION = "intelligence_bundle/1.0"

REQUIRED_DOMAINS = frozenset(
    {
        "repository",
        "engineering",
        "delivery",
        "risk",
        "recommendations",
    }
)


def validate_intelligence_bundle(data: dict[str, Any]) -> None:
    """Validate IntelligenceBundle.to_dict() shape."""
    missing = REQUIRED_DOMAINS - set(data.keys())
    if missing:
        raise ValueError(f"IntelligenceBundle missing domains: {sorted(missing)}")
    for domain in REQUIRED_DOMAINS:
        if not isinstance(data[domain], dict):
            raise TypeError(f"IntelligenceBundle.{domain} must be a dict")


def intelligence_bundle_descriptor() -> dict[str, str]:
    return {
        "name": "IntelligenceBundle",
        "schema_version": INTELLIGENCE_BUNDLE_SCHEMA_VERSION,
        "module": "venruk.intelligence.services.bundle",
        "coordinator": "venruk.intelligence.coordinator",
    }
