"""Gen3 learning context via public API only."""
from __future__ import annotations


def load_learning_context(organization_id: str = "default") -> dict[str, Any]:
    try:
        from venruk.learning.fabric import LearningFabric

        trends = LearningFabric().trends(organization_id)
        return {"trends_available": bool(trends), "organization_id": organization_id}
    except Exception:
        return {"trends_available": False, "organization_id": organization_id}
