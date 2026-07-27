"""ENG-* capability catalog — VPAS implementation program (Sprint 0/1)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

CapabilityStatus = Literal["implemented", "partial", "missing"]


@dataclass(frozen=True)
class EngCapabilityRecord:
    eng_id: str
    name: str
    layer: str
    module: str
    status: CapabilityStatus
    vpas_doc: str
    dependencies: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, str | tuple[str, ...]]:
        return {
            "eng_id": self.eng_id,
            "name": self.name,
            "layer": self.layer,
            "module": self.module,
            "status": self.status,
            "vpas_doc": self.vpas_doc,
            "dependencies": self.dependencies,
        }


def _pc(
    eng_id: str,
    name: str,
    module: str,
    status: CapabilityStatus,
    vpas_doc: str,
    *deps: str,
) -> EngCapabilityRecord:
    return EngCapabilityRecord(
        eng_id=eng_id,
        name=name,
        layer="platform_core",
        module=module,
        status=status,
        vpas_doc=vpas_doc,
        dependencies=deps,
    )


# Part 02 — Platform Core (ENG-0000…ENG-0011)
PLATFORM_CORE_CATALOG: tuple[EngCapabilityRecord, ...] = (
    _pc(
        "ENG-0000",
        "Platform Core Coordinator",
        "venruk.app.core_coordinator",
        "partial",
        "10_PLATFORM_CORE.md",
        "ENG-0008",
    ),
    _pc(
        "ENG-0001",
        "Compute Plane",
        "venruk.pipeline",
        "implemented",
        "11_COMPUTE_PLANE.md",
    ),
    _pc(
        "ENG-0002",
        "Persistence Plane",
        "venruk.store",
        "implemented",
        "13_PERSISTENCE_PLANE.md",
    ),
    _pc(
        "ENG-0003",
        "Engineering Workspace",
        "venruk.workspace",
        "implemented",
        "15_ENGINEERING_WORKSPACE.md",
        "ENG-0001",
        "ENG-0002",
    ),
    _pc(
        "ENG-0004",
        "Engineering Memory",
        "venruk.intelligence.memory_store",
        "partial",
        "14_ENGINEERING_MEMORY.md",
        "ENG-0002",
    ),
    _pc(
        "ENG-0005",
        "Engineering Snapshot Store",
        "venruk.contracts.snapshot",
        "implemented",
        "17_ENGINEERING_SNAPSHOT.md",
        "ENG-0002",
    ),
    _pc(
        "ENG-0006",
        "Event Bus",
        "venruk.contracts.event_bus",
        "partial",
        "16_EVENT_BUS.md",
    ),
    _pc(
        "ENG-0007",
        "Contract Plane",
        "venruk.contracts",
        "partial",
        "23_CONTRACT_PLANE.md",
    ),
    _pc(
        "ENG-0008",
        "Capability Registry",
        "venruk.platform.eng_capability_registry",
        "partial",
        "12_CAPABILITY_REGISTRY.md",
        "ENG-0007",
    ),
    _pc(
        "ENG-0009",
        "Plugin Registry",
        "venruk.plugins.platform_registry",
        "partial",
        "13_PLUGIN_REGISTRY.md",
        "ENG-0008",
    ),
    _pc(
        "ENG-0010",
        "Scanner Registry",
        "venruk.scanners.registry",
        "partial",
        "14_SCANNER_REGISTRY.md",
        "ENG-0009",
    ),
    _pc(
        "ENG-0011",
        "Platform Policies",
        "venruk.governance",
        "partial",
        "15_PLATFORM_POLICIES.md",
        "ENG-0008",
    ),
)


def _layer(
    layer: str,
    eng_id: str,
    name: str,
    module: str,
    status: CapabilityStatus,
    vpas_doc: str,
    *deps: str,
) -> EngCapabilityRecord:
    return EngCapabilityRecord(
        eng_id=eng_id,
        name=name,
        layer=layer,
        module=module,
        status=status,
        vpas_doc=vpas_doc,
        dependencies=deps,
    )


# Extended catalog — remaining ENG-* from Sprint 0 module mapping (lookup only).
EXTENDED_CATALOG: tuple[EngCapabilityRecord, ...] = (
    # Part 03 — Intelligence
    _layer("platform_intelligence", "ENG-0100", "Intelligence Coordinator", "venruk.intelligence.coordinator", "partial", "20_INTELLIGENCE_COORDINATOR.md", "ENG-0008"),
    _layer("platform_intelligence", "ENG-0101", "Repository Intelligence", "venruk.intelligence.repository", "partial", "21_REPOSITORY_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0102", "Engineering Intelligence", "venruk.intelligence.services", "partial", "22_ENGINEERING_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0103", "Security Intelligence", "venruk.scanners", "partial", "27_SECURITY_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0104", "Architecture Intelligence", "venruk.scanners.architecture", "partial", "25_ARCHITECTURE_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0105", "Quality Intelligence", "venruk.scanners.quality", "partial", "28_QUALITY_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0106", "Delivery Intelligence", "venruk.analytics.dora", "partial", "29_DELIVERY_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0107", "Business Intelligence", "venruk.intelligence.business_impact", "partial", "32_BUSINESS_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0108", "Organization Intelligence", "venruk.intelligence.organization", "partial", "33_ORGANIZATION_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0109", "Memory Intelligence", "venruk.intelligence.fingerprint", "partial", "34_MEMORY_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0110", "Conversation Intelligence", "venruk.intelligence.conversation", "partial", "30_CONVERSATION_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0111", "AI Intelligence", "venruk.ai", "partial", "31_AI_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0112", "Observability Intelligence", "venruk.platform.slo_monitor", "partial", "32_OBSERVABILITY_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0113", "Policy Intelligence", "venruk.governance", "partial", "33_POLICY_INTELLIGENCE.md"),
    _layer("platform_intelligence", "ENG-0114", "Capability Intelligence", "venruk.intelligence.capability_intelligence", "partial", "34_CAPABILITY_INTELLIGENCE.md", "ENG-0008"),
    # Part 04 — Reasoning
    _layer("engineering_reasoning", "ENG-0200", "Reasoning Layer", "venruk.reasoning", "partial", "00_REASONING_LAYER.md"),
    _layer("engineering_reasoning", "ENG-0201", "Reasoning Coordinator", "venruk.reasoning.coordinator", "partial", "01_REASONING_COORDINATOR.md", "ENG-0200"),
    _layer("engineering_reasoning", "ENG-0202", "Reasoning Strategy Registry", "venruk.reasoning.strategy_registry", "partial", "02_REASONING_STRATEGY_REGISTRY.md"),
    _layer("engineering_reasoning", "ENG-0204", "Reasoning Engines", "venruk.reasoning", "partial", "04_REASONING_ENGINES.md"),
    _layer("engineering_reasoning", "ENG-0205", "Reasoning Graph", "venruk.intelligence.graph", "partial", "05_REASONING_GRAPH.md"),
    _layer("engineering_reasoning", "ENG-0206", "Decision Intelligence", "venruk.reasoning.decision_intelligence", "partial", "06_DECISION_INTELLIGENCE.md"),
    _layer("engineering_reasoning", "ENG-0207", "Prediction Engine", "venruk.reasoning.prediction_engine", "partial", "07_PREDICTION_ENGINE.md"),
    _layer("engineering_reasoning", "ENG-0208", "Scenario Engine", "venruk.reasoning.scenario_engine", "partial", "08_SCENARIO_ENGINE.md"),
    _layer("engineering_reasoning", "ENG-0209", "Recommendation Engine", "venruk.reasoning.recommendation_engine", "partial", "09_RECOMMENDATION_ENGINE.md"),
    _layer("engineering_reasoning", "ENG-0210", "Reasoning Explainability", "venruk.reasoning.explainability", "partial", "10_REASONING_EXPLAINABILITY.md"),
    _layer("engineering_reasoning", "ENG-0211", "Reasoning Governance", "venruk.reasoning.governance", "partial", "11_REASONING_GOVERNANCE.md"),
    _layer("engineering_reasoning", "ENG-0212", "Reasoning Observability", "venruk.reasoning.observability", "partial", "12_REASONING_OBSERVABILITY.md"),
    _layer("engineering_reasoning", "ENG-0213", "Reasoning Runtime", "venruk.reasoning.runtime", "partial", "13_REASONING_RUNTIME.md"),
    # Part 05 — Engineering Experience
    _layer("engineering_experience", "ENG-0300", "Experience Coordinator", "venruk.experience.coordinator", "partial", "00_EXPERIENCE_COORDINATOR.md"),
    _layer("engineering_experience", "ENG-0301", "Context Engine", "venruk.experience.context_engine", "partial", "01_CONTEXT_ENGINE.md"),
    _layer("engineering_experience", "ENG-0302", "Intent Engine", "venruk.platform.intent", "partial", "02_INTENT_ENGINE.md"),
    _layer("engineering_experience", "ENG-0303", "Experience Engine", "venruk.platform.composition", "partial", "03_EXPERIENCE_ENGINE.md"),
    _layer("engineering_experience", "ENG-0304", "Personalization Engine", "venruk.platform.personalization", "partial", "04_PERSONALIZATION_ENGINE.md"),
    _layer("engineering_experience", "ENG-0305", "Adaptive Composition Engine", "venruk.platform.composition", "partial", "05_ADAPTIVE_COMPOSITION.md"),
    _layer("engineering_experience", "ENG-0306", "Layout Engine", "venruk.experience.layout_engine", "partial", "06_LAYOUT_ENGINE.md"),
    _layer("engineering_experience", "ENG-0307", "Notification Engine", "venruk.dashboard.notify_routes", "partial", "07_NOTIFICATION_ENGINE.md"),
    _layer("engineering_experience", "ENG-0308", "Workspace Memory", "venruk.experience.workspace_memory", "partial", "08_WORKSPACE_MEMORY.md"),
    _layer("engineering_experience", "ENG-0309", "Workspace Navigation", "venruk.experience.navigation", "partial", "09_WORKSPACE_NAVIGATION.md"),
    _layer("engineering_experience", "ENG-0310", "Experience Search", "venruk.experience.search", "partial", "10_EXPERIENCE_SEARCH.md"),
    _layer("engineering_experience", "ENG-0311", "Experience Analytics", "venruk.experience.analytics", "partial", "11_EXPERIENCE_ANALYTICS.md"),
    # Part 06 — Presentation Platform
    _layer("presentation_platform", "ENG-0400", "Presentation Coordinator", "venruk.app.face_service", "partial", "00_PRESENTATION_COORDINATOR.md"),
    _layer("presentation_platform", "ENG-0401", "Engineering Projection Engine", "venruk.projections.engineering_projection", "implemented", "01_ENGINEERING_PROJECTION.md"),
    _layer("presentation_platform", "ENG-0402", "Projection Builder", "venruk.projections.builder", "implemented", "02_PROJECTION_BUILDER.md"),
    _layer("presentation_platform", "ENG-0403", "Widget Registry", "venruk.projections.widget_catalog", "implemented", "03_WIDGET_REGISTRY.md"),
    _layer("presentation_platform", "ENG-0404", "Widget SDK", "venruk.projections.widget_sdk", "partial", "04_WIDGET_SDK.md"),
    _layer("presentation_platform", "ENG-0405", "Rendering Engine", "venruk.dashboard.web", "partial", "05_RENDERING_ENGINE.md"),
    _layer("presentation_platform", "ENG-0406", "Export Engine", "venruk.reports.generator", "partial", "06_EXPORT_ENGINE.md"),
    _layer("presentation_platform", "ENG-0407", "REST API", "venruk.dashboard.server", "partial", "07_REST_API.md"),
    _layer("presentation_platform", "ENG-0408", "MCP Server", "venruk.integrations.mcp_server", "implemented", "08_MCP_SERVER.md"),
    _layer("presentation_platform", "ENG-0409", "IDE Integration", "venruk.integrations.ide_integration", "partial", "09_IDE_INTEGRATION.md"),
    _layer("presentation_platform", "ENG-0410", "Web Dashboard", "venruk.dashboard.web", "implemented", "10_WEB_DASHBOARD.md"),
    _layer("presentation_platform", "ENG-0411", "CLI Interface", "venruk.cli.app", "implemented", "11_CLI_INTERFACE.md"),
    _layer("presentation_platform", "ENG-0412", "GitHub PR Renderer", "venruk.copilot.integrations", "partial", "12_GITHUB_PR_RENDERER.md"),
    _layer("presentation_platform", "ENG-0413", "SARIF Renderer", "venruk.reports.sarif", "implemented", "13_SARIF_RENDERER.md"),
    _layer("presentation_platform", "ENG-0414", "HTML/PDF Renderer", "venruk.reports.html", "partial", "14_HTML_PDF_RENDERER.md"),
    _layer("presentation_platform", "ENG-0415", "Slack/Teams Renderer", "venruk.presentation.renderers.slack_teams", "partial", "15_SLACK_TEAMS_RENDERER.md"),
    _layer("presentation_platform", "ENG-0416", "Wallboard Renderer", "venruk.presentation.renderers.wallboard", "partial", "16_WALLBOARD_RENDERER.md"),
    _layer("presentation_platform", "ENG-0417", "Mobile Renderer", "venruk.presentation.renderers.mobile", "partial", "17_MOBILE_RENDERER.md"),
    # Part 07 — Engineering Operating System
    _layer("engineering_os", "ENG-0700", "Engineering OS Coordinator", "venruk.engineering_os.coordinator", "partial", "00_ENGINEERING_OS_COORDINATOR.md"),
    _layer("engineering_os", "ENG-0701", "Platform Runtime", "venruk.platform.health", "partial", "01_PLATFORM_RUNTIME.md"),
    _layer("engineering_os", "ENG-0702", "Workflow Engine", "venruk.workflow.engine", "partial", "02_WORKFLOW_ENGINE.md"),
    _layer("engineering_os", "ENG-0703", "Scheduler", "venruk.fleet.scheduler", "partial", "03_SCHEDULER.md"),
    _layer("engineering_os", "ENG-0704", "Job Engine", "venruk.app.job_orchestrator", "partial", "04_JOB_ENGINE.md"),
    _layer("engineering_os", "ENG-0705", "Agent Runtime", "venruk.autonomous.engine", "partial", "05_AGENT_RUNTIME.md"),
    _layer("engineering_os", "ENG-0706", "Automation Engine", "venruk.fixes.autonomous", "partial", "06_AUTOMATION_ENGINE.md"),
    _layer("engineering_os", "ENG-0707", "User Runtime", "venruk.trust.identity", "partial", "07_USER_RUNTIME.md"),
    _layer("engineering_os", "ENG-0708", "Tenant Runtime", "venruk.store.tenant_router", "partial", "08_TENANT_RUNTIME.md"),
    _layer("engineering_os", "ENG-0709", "Licensing Runtime", "venruk.engineering_os.licensing_runtime", "partial", "09_LICENSING_RUNTIME.md"),
    _layer("engineering_os", "ENG-0710", "Capability Runtime", "venruk.engineering_os.capability_runtime", "partial", "10_CAPABILITY_RUNTIME.md"),
    _layer("engineering_os", "ENG-0711", "Plugin Runtime", "venruk.plugins.loader", "partial", "11_PLUGIN_RUNTIME.md"),
    _layer("engineering_os", "ENG-0712", "Command Bus", "venruk.engineering_os.command_bus", "partial", "12_COMMAND_BUS.md"),
    _layer("engineering_os", "ENG-0713", "Event Bus (OS)", "venruk.platform.event_bus", "partial", "13_EVENT_BUS_OS.md"),
    _layer("engineering_os", "ENG-0714", "Feature Flags", "venruk.engineering_os.feature_flags", "partial", "14_FEATURE_FLAGS.md"),
    _layer("engineering_os", "ENG-0715", "System Configuration", "venruk.engineering_os.config", "partial", "15_SYSTEM_CONFIGURATION.md"),
    _layer("engineering_os", "ENG-0716", "API Gateway Runtime", "venruk.engineering_os.api_gateway", "partial", "16_API_GATEWAY.md"),
    _layer("engineering_os", "ENG-0717", "Cluster Runtime", "venruk.engineering_os.cluster_runtime", "partial", "17_CLUSTER_RUNTIME.md"),
    _layer("engineering_os", "ENG-0718", "Background Services", "venruk.engineering_os.background", "partial", "18_BACKGROUND_SERVICES.md"),
    _layer("engineering_os", "ENG-0719", "Operations Manager", "venruk.platform.slo_monitor", "partial", "19_OPERATIONS_MANAGER.md"),
    _layer("engineering_os", "ENG-0720", "System Health", "venruk.platform.health", "partial", "20_SYSTEM_HEALTH.md"),
    _layer("engineering_os", "ENG-0721", "Upgrade Manager", "venruk.engineering_os.upgrade_manager", "partial", "21_UPGRADE_MANAGER.md"),
    # Part 08 — Enterprise Platform
    _layer("enterprise_platform", "ENG-0800", "Enterprise Coordinator", "venruk.enterprise.coordinator", "partial", "00_ENTERPRISE_COORDINATOR.md"),
    _layer("enterprise_platform", "ENG-0801", "Organization Management", "venruk.fabric", "partial", "01_ORGANIZATION_MANAGEMENT.md"),
    _layer("enterprise_platform", "ENG-0802", "Multi-Tenancy", "venruk.store.tenant_router", "partial", "02_MULTI_TENANCY.md"),
    _layer("enterprise_platform", "ENG-0803", "Identity Management", "venruk.trust.identity", "partial", "03_IDENTITY_MANAGEMENT.md"),
    _layer("enterprise_platform", "ENG-0804", "RBAC Authorization", "venruk.trust.scopes", "partial", "04_RBAC_AUTHORIZATION.md"),
    _layer("enterprise_platform", "ENG-0805", "Enterprise Policy Engine", "venruk.governance", "partial", "05_ENTERPRISE_POLICY.md"),
    _layer("enterprise_platform", "ENG-0806", "Compliance Management", "venruk.compliance", "partial", "06_COMPLIANCE_MANAGEMENT.md"),
    _layer("enterprise_platform", "ENG-0807", "Audit Platform", "venruk.trust.audit", "partial", "07_AUDIT_PLATFORM.md"),
    _layer("enterprise_platform", "ENG-0808", "Licensing Platform", "venruk.enterprise.licensing", "partial", "08_LICENSING_PLATFORM.md"),
    _layer("enterprise_platform", "ENG-0809", "Capability Packs", "venruk.enterprise.capability_packs", "partial", "09_CAPABILITY_PACKS.md"),
    _layer("enterprise_platform", "ENG-0810", "Plugin Marketplace", "venruk.ecosystem.marketplace", "partial", "10_PLUGIN_MARKETPLACE.md"),
    _layer("enterprise_platform", "ENG-0811", "Fleet Management", "venruk.fleet", "partial", "11_FLEET_MANAGEMENT.md"),
    _layer("enterprise_platform", "ENG-0812", "Portfolio Management", "venruk.enterprise.portfolio", "partial", "12_PORTFOLIO_MANAGEMENT.md"),
    _layer("enterprise_platform", "ENG-0813", "Enterprise Analytics", "venruk.enterprise.analytics", "partial", "13_ENTERPRISE_ANALYTICS.md"),
    _layer("enterprise_platform", "ENG-0814", "Data Residency", "venruk.store.residency", "partial", "14_DATA_RESIDENCY.md"),
    _layer("enterprise_platform", "ENG-0815", "Enterprise Administration", "venruk.dashboard.enterprise", "partial", "15_ENTERPRISE_ADMIN.md"),
    # Part 09 — Future Evolution
    _layer("future_evolution", "ENG-0900", "Future Evolution Coordinator", "venruk.intelligence.evolution", "missing", "00_FUTURE_EVOLUTION.md"),
    _layer("future_evolution", "ENG-0901", "Engineering Genome", "", "missing", "01_ENGINEERING_GENOME.md"),
    _layer("future_evolution", "ENG-0902", "Knowledge Commons", "", "missing", "02_KNOWLEDGE_COMMONS.md"),
    _layer("future_evolution", "ENG-0903", "Autonomous Engineering", "venruk.autonomous", "missing", "03_AUTONOMOUS_ENGINEERING.md"),
    _layer("future_evolution", "ENG-0904", "Federated Engineering", "", "missing", "04_FEDERATED_ENGINEERING.md"),
    _layer("future_evolution", "ENG-0905", "Engineering Civilization", "", "missing", "05_ENGINEERING_CIVILIZATION.md"),
    _layer("future_evolution", "ENG-0906", "Evolution Runtime", "", "missing", "06_EVOLUTION_RUNTIME.md"),
    _layer("future_evolution", "ENG-0907", "Genome Registry", "", "missing", "07_GENOME_REGISTRY.md"),
)


def full_catalog() -> dict[str, EngCapabilityRecord]:
    """All registered ENG-* capabilities (116 VPAS registry entries)."""
    records: dict[str, EngCapabilityRecord] = {}
    for rec in (*PLATFORM_CORE_CATALOG, *EXTENDED_CATALOG):
        records[rec.eng_id] = rec
    return records
