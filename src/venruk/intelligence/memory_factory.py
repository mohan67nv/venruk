"""P6-12 — Engineering Memory store factory."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from venruk.intelligence.memory_store import EngineeringMemoryStore


def create_engineering_memory_store(
    project_root: Path | str,
    *,
    tenant_id: str = "default",
    database_url: str | None = None,
) -> Any:
    """Select pgvector Postgres store when DATABASE_URL is configured."""
    url = database_url or os.environ.get("DATABASE_URL", "")
    if url:
        from venruk.intelligence.pgvector_memory import PgvectorEngineeringMemoryStore

        return PgvectorEngineeringMemoryStore(database_url=url, tenant_id=tenant_id)
    return EngineeringMemoryStore(project_root)
