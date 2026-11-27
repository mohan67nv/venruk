"""
Y34 + Y36 — /v1/api/* BFF routes.

Y34: Org · Prediction · Business · Threat · Memory · Personalization · Intent · Compose.
Y36: Provenance · Remediation · Conversation · Policies · AI usage ·
     Live-status · 2031 workspace modes registry.

All routes enforce the tier domain matrix via TierDomainGuard.
403 ProblemDetail returned when the tenant's tier does not include the domain.
Follows Foundation API contracts: cursor pagination, RFC 9457 errors.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI

from venruk.dashboard.routes.account_entitlements_routes import register_account_entitlements_routes
from venruk.dashboard.routes.common import (
    DEFAULT_PROJECT_ROOT,
    _parse_tenant_config,
    _require_domain,
)
from venruk.dashboard.routes.enterprise_routes import register_enterprise_routes
from venruk.dashboard.routes.execution_routes import register_execution_routes
from venruk.dashboard.routes.github_app_routes import register_github_app_routes
from venruk.dashboard.routes.governance_routes import register_governance_routes
from venruk.dashboard.routes.knowledge_routes import register_knowledge_routes
from venruk.dashboard.routes.launch_routes import register_launch_routes
from venruk.dashboard.routes.learning_routes import register_learning_routes
from venruk.dashboard.routes.os_routes import register_os_routes
from venruk.dashboard.routes.platform_routes import register_platform_routes
from venruk.dashboard.routes.product_routes import register_product_routes
from venruk.dashboard.routes.reports_routes import register_reports_routes
from venruk.dashboard.routes.settings_admin_routes import register_settings_admin_routes
from venruk.dashboard.routes.workspace_knowledge_routes import register_workspace_knowledge_routes
from venruk.dashboard.routes.workspace_routes import (
    build_workspace_route_services,
    register_workspace_routes,
)
from venruk.dashboard.routes.workspace_scans_routes import register_workspace_scans_routes
from venruk.dashboard.routes.workspace_segment_routes import register_workspace_segment_routes
from venruk.intelligence.organization import OrganizationIntelligence

__all__ = [
    "DEFAULT_PROJECT_ROOT",
    "register_v1_routes",
    "_parse_tenant_config",
    "_require_domain",
]


def register_v1_routes(
    app: FastAPI,
    project_root: Path | str = DEFAULT_PROJECT_ROOT,
) -> None:
    root = Path(project_root).resolve()
    org = OrganizationIntelligence()

    from venruk.engineering_os.coordinator import get_engineering_os_coordinator
    from venruk.enterprise.coordinator import get_enterprise_coordinator
    from venruk.governance.natural_language import PolicyCompiler

    workspace_services = build_workspace_route_services(root)
    os_coordinator = get_engineering_os_coordinator(project_root=root)
    enterprise_coordinator = get_enterprise_coordinator(project_root=root)
    policy_compiler = PolicyCompiler(root)

    register_workspace_routes(app, workspace_services)
    register_os_routes(app, root, os_coordinator)
    register_enterprise_routes(app, root, org, enterprise_coordinator, policy_compiler)
    register_governance_routes(app, root)
    register_product_routes(app, root, workspace_services.workspace_service)
    register_execution_routes(app, root, workspace_services.workspace_service)
    register_knowledge_routes(app, root, workspace_services.workspace_service)
    register_learning_routes(app, root)
    register_reports_routes(app, root)
    register_workspace_scans_routes(app, root)
    register_workspace_knowledge_routes(app, root, workspace_services.workspace_service)
    register_workspace_segment_routes(app, root)
    register_account_entitlements_routes(app)
    register_platform_routes(app)
    register_settings_admin_routes(app, root)
    register_github_app_routes(app, root)
    register_launch_routes(app, root)
