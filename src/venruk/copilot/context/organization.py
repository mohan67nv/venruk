"""Gen2 organization context via public API only."""
from __future__ import annotations

from typing import Any


def load_organization_context(fabric: Any | None) -> dict[str, Any]:
    if fabric is None:
        return {}
    try:
        repos = fabric.repositories()
        return {"repository_count": len(repos), "organization_id": getattr(
            getattr(fabric, "organization_memory", None), "organization_id", "default"
        )}
    except Exception:
        return {}
