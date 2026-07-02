"""P6-15 — ModelRouter Enterprise AI budget caps."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from venruk.ai.budget import (
    AIBudgetExceededError,
    DEFAULT_ENTERPRISE_MONTHLY_TOKEN_CAP,
    TenantAIBudgetEnforcer,
)
from venruk.ai.router import ModelRouter, TaskType


def test_model_router_enforces_monthly_token_cap(tmp_path: Path) -> None:
    doc = Path("docs/operations/AI_BUDGET_ENTERPRISE.md")
    assert doc.is_file()

    cap = 100
    router = ModelRouter(
        project_root=tmp_path,
        tenant_id="tenant-cap",
        monthly_token_cap=cap,
    )
    asyncio.run(router.invoke(TaskType.BRIEF_GENERATION, " ".join(["word"] * 40)))

    with pytest.raises(AIBudgetExceededError):
        asyncio.run(router.invoke(TaskType.SECURITY_REASONING, " ".join(["token"] * 80)))


def test_budget_enforcer_status(tmp_path: Path) -> None:
    enforcer = TenantAIBudgetEnforcer.enterprise_default(tmp_path, "tenant-enterprise")
    assert enforcer._budget.monthly_token_cap == DEFAULT_ENTERPRISE_MONTHLY_TOKEN_CAP

    router = ModelRouter(
        project_root=tmp_path,
        tenant_id="tenant-enterprise",
        monthly_token_cap=DEFAULT_ENTERPRISE_MONTHLY_TOKEN_CAP,
    )
    asyncio.run(router.invoke(TaskType.FINDING_CLASSIFICATION, "classify finding"))
    status = enforcer.budget_status()
    assert status["within_budget"] is True
    assert status["tokens_used"] > 0

    evidence = {
        "sprint": "P6-15",
        "default_enterprise_cap": DEFAULT_ENTERPRISE_MONTHLY_TOKEN_CAP,
        "budget_enforced": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-15-model-router-budget.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
