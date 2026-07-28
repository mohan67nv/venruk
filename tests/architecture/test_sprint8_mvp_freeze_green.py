"""Sprint 8 — Venruk MVP Freeze: coordinator integration + platform path."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.app.job_orchestrator import reset_job_orchestrator
from venruk.engineering_os.coordinator import reset_engineering_os_coordinator
from venruk.enterprise.coordinator import reset_enterprise_coordinator
from venruk.experience.coordinator import reset_experience_coordinator
from venruk.fleet.materialized_store import MaterializedFleetStore, MaterializedRepoSummary
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import get_eng_capability_registry, reset_eng_capability_registry
from venruk.platform.event_spine import reset_event_spine_router
from venruk.platform.tier_gate import TenantConfig, Tier
from venruk.presentation.coordinator import reset_presentation_coordinator
from venruk.reasoning.coordinator import reset_reasoning_coordinator
from venruk.trust.identity import IdentityContext
from venruk.workspace import create_workspace

COORDINATOR_ENG_IDS = (
    "ENG-0000",
    "ENG-0100",
    "ENG-0201",
    "ENG-0300",
    "ENG-0400",
    "ENG-0700",
    "ENG-0800",
)


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_event_spine_router()
    reset_job_orchestrator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_experience_coordinator()
    reset_presentation_coordinator()
    reset_engineering_os_coordinator()
    reset_enterprise_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_event_spine_router()
    reset_job_orchestrator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_experience_coordinator()
    reset_presentation_coordinator()
    reset_engineering_os_coordinator()
    reset_enterprise_coordinator()


def _seed_portfolio(root: Path, org_id: str = "org-mvp") -> None:
    store = MaterializedFleetStore(root)
    now = datetime.now(UTC).isoformat()
    store.upsert_repo(
        MaterializedRepoSummary(
            org_id=org_id,
            repo_id="repo-mvp",
            computed_at=now,
            status="current",
            error=None,
            staleness_policy="default",
            health_score=90.0,
            critical_count=0,
            trend_7d=0.05,
            last_scan_id="scan-mvp",
        )
    )


def test_mvp_all_seven_coordinators_registered() -> None:
    from venruk.engineering_os.coordinator import get_engineering_os_coordinator
    from venruk.enterprise.coordinator import get_enterprise_coordinator
    from venruk.presentation.coordinator import get_presentation_coordinator

    get_presentation_coordinator()
    get_engineering_os_coordinator()
    get_enterprise_coordinator()

    registry = get_eng_capability_registry()
    for eng_id in COORDINATOR_ENG_IDS:
        rec = registry.get(eng_id)
        assert rec.eng_id == eng_id
        assert rec.status in {"partial", "implemented"}


def test_mvp_platform_core_exposes_all_layer_coordinators() -> None:
    core = get_platform_core_coordinator()
    assert core.intelligence_coordinator.ENG_ID == "ENG-0100"
    assert core.reasoning_coordinator.ENG_ID == "ENG-0201"
    assert core.experience_coordinator.ENG_ID == "ENG-0300"
    from venruk.presentation.coordinator import get_presentation_coordinator
    from venruk.engineering_os.coordinator import get_engineering_os_coordinator
    from venruk.enterprise.coordinator import get_enterprise_coordinator

    assert get_presentation_coordinator().ENG_ID == "ENG-0400"
    assert get_engineering_os_coordinator().ENG_ID == "ENG-0700"
    assert get_enterprise_coordinator().ENG_ID == "ENG-0800"


def test_mvp_path_intelligence_and_reasoning(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("eval(user_input)\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    core = get_platform_core_coordinator()
    intel = core.derive_intelligence(ws, project_root=root)
    assert intel.repository is not None
    reasoning = core.reason(ws, intel)
    assert reasoning.trace_id.startswith("rtrace-")
    assert reasoning.recommendations is not None


def test_mvp_path_experience_and_presentation(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "main.py").write_text("password = 'secret'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    tenant = TenantConfig(tier=Tier.BUSINESS)

    core = get_platform_core_coordinator()
    intel = core.derive_intelligence(ws, project_root=root)
    experience = core.compose_experience(
        ws,
        mode_id="engineering",
        query="security posture",
        intelligence=intel,
        project_root=root,
    )
    assert experience.composition_strategy in {"adaptive", "static"}
    assert experience.widget_ids

    presentation = core.present(
        ws,
        "engineering",
        intelligence=intel,
        tenant=tenant,
        project_root=root,
    )
    assert presentation.view.get("kind") == "engineering"
    assert presentation.version == "presentation-result/1.0"


def test_mvp_path_os_and_enterprise(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    _seed_portfolio(root)

    core = get_platform_core_coordinator()
    os_result = core.operate(
        "workspace.build",
        payload={"project_root": str(root)},
        project_root=root,
    )
    assert os_result.status == "succeeded"

    admin = IdentityContext(subject_id="mvp-admin", tenant_id="org-mvp", roles=("admin",))
    ent_result = core.manage_enterprise(
        "portfolio.view",
        identity=admin,
        payload={"org_id": "org-mvp"},
        tenant=TenantConfig(tier=Tier.TEAM, tenant_id="org-mvp"),
        project_root=root,
    )
    assert ent_result.status == "succeeded"
    assert ent_result.result["org_id"] == "org-mvp"


def test_mvp_end_to_end_platform_pipeline(tmp_path: Path) -> None:
    """Snapshot → Intelligence → Reasoning → Experience → Presentation → OS → Enterprise."""
    root = tmp_path / "proj"
    root.mkdir()
    (root / "service.py").write_text("api_key = 'hardcoded'\n")
    _seed_portfolio(root, org_id="tenant-mvp")
    tenant = TenantConfig(tier=Tier.BUSINESS, tenant_id="tenant-mvp")

    core = get_platform_core_coordinator()
    ws = create_workspace(root, persist=False, notify_runtime=False)
    intel = core.derive_intelligence(ws, project_root=root)
    reasoning = core.reason(ws, intel)
    experience = core.compose_experience(ws, intelligence=intel, project_root=root)
    presentation = core.present(ws, "security", intelligence=intel, tenant=tenant, project_root=root)
    os_result = core.operate("scan.run", payload={"repo_id": ws.repo_id}, project_root=root)
    license = core.check_enterprise_license(tenant, project_root=root)
    portfolio = core.get_enterprise_portfolio("tenant-mvp", project_root=root, recompute=True)

    assert reasoning.trace_id
    assert experience.layout.hero_widgets
    assert presentation.view.get("kind") == "security"
    assert os_result.status == "succeeded"
    assert license.entitled is True
    assert portfolio.portfolio["repo_count"] == 1


def test_mvp_sprint_gates_regression_inventory() -> None:
    """All sprint 1–7 gate modules import cleanly for MVP certification."""
    import importlib

    modules = [
        "tests.unit.platform.test_sprint1_platform_core_green",
        "tests.unit.platform.test_sprint2_platform_intelligence_green",
        "tests.unit.reasoning.test_sprint3_engineering_reasoning_green",
        "tests.unit.experience.test_sprint4_engineering_experience_green",
        "tests.unit.presentation.test_sprint5_presentation_platform_green",
        "tests.unit.engineering_os.test_sprint6_engineering_os_green",
        "tests.unit.enterprise.test_sprint7_enterprise_platform_green",
    ]
    for name in modules:
        importlib.import_module(name)
