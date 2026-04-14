"""Gen1 repository context via public API only."""
from __future__ import annotations

from typing import Any


def load_repository_context(platform_result: Any | None) -> dict[str, Any]:
    if platform_result is None:
        return {}
    return {
        "scan_id": getattr(platform_result, "scan_id", ""),
        "repo_id": getattr(platform_result, "repo_id", ""),
        "finding_count": getattr(platform_result, "finding_count", 0),
        "entity_count": getattr(platform_result, "entity_count", 0),
        "capability_count": getattr(platform_result, "capability_count", 0),
        "repository_health": getattr(platform_result, "repository_health", ""),
    }
