"""P6-12 — pgvector engineering memory store + factory."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from venruk.intelligence.memory_factory import create_engineering_memory_store
from venruk.intelligence.memory_store import EngineeringMemoryStore
from venruk.intelligence.pgvector_memory import PgvectorEngineeringMemoryStore, ensure_pgvector_extension


def test_pgvector_memory_recall_and_factory(monkeypatch, tmp_path: Path) -> None:
    url = "sqlite:///:memory:"
    monkeypatch.setenv("DATABASE_URL", url)

    store = PgvectorEngineeringMemoryStore(database_url=url, tenant_id="tenant-p6-12")
    assert store.deployment_status()["backend"] == "sqlite"
    assert ensure_pgvector_extension(store._engine) is False

    async def run() -> None:
        await store.add_memory(
            finding_fingerprint="fp-sql-injection-auth",
            finding_category="security.sast",
            decision="fixed",
            decision_reason="Parameterized queries",
            actor="engineer-a",
            time_to_decision_hours=4.0,
            recommendation_rank=1,
            tenant_id="tenant-p6-12",
        )
        await store.add_memory(
            finding_fingerprint="fp-xss-template",
            finding_category="security.sast",
            decision="accepted_risk",
            decision_reason="CSP mitigates",
            actor="engineer-b",
            time_to_decision_hours=0.0,
            recommendation_rank=2,
            tenant_id="tenant-p6-12",
        )
        exact = await store.recall("fp-sql-injection-auth")
        assert len(exact) == 1
        assert exact[0].decision == "fixed"

        semantic = await store.recall("fp-near-sql-injection")
        assert len(semantic) >= 1

        summary = await store.pattern_summary("security.sast")
        assert summary.times_seen == 2
        assert summary.fixed == 1

    asyncio.run(run())

    factory_store = create_engineering_memory_store(tmp_path, tenant_id="tenant-p6-12")
    assert isinstance(factory_store, PgvectorEngineeringMemoryStore)

    monkeypatch.delenv("DATABASE_URL", raising=False)
    fallback = create_engineering_memory_store(tmp_path)
    assert isinstance(fallback, EngineeringMemoryStore)

    evidence = {
        "sprint": "P6-12",
        "backend": "sqlite",
        "pgvector_extension": False,
        "recall_exact": True,
        "recall_semantic": True,
        "factory_pgvector": True,
        "factory_filesystem_fallback": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-12-pgvector-memory.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
