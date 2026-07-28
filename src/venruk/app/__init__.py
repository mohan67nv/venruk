"""
Application services layer.

ScanService is the user-facing application service that CLI commands,
CI adapters, and future API servers should call.

Phase 0+ exports:
  ScanService                      Full scan workflow
  DeploymentProfile                Progressive capability activation (ADR-003)
  IntelligenceRuntimeOrchestrator  scan → store → Gen1–3 loop (ADR-002)
"""

from venruk.app.core_coordinator import (
    PlatformCoreCoordinator,
    get_platform_core_coordinator,
    reset_platform_core_coordinator,
)
from venruk.app.deployment_profile import DeploymentProfile
from venruk.app.runtime_orchestrator import (
    IntelligenceRuntimeOrchestrator,
    IntelligenceRunResult,
)
from venruk.app.scan_service import ScanService
from venruk.app.workspace_service import WorkspaceService

__all__ = [
    "PlatformCoreCoordinator",
    "ScanService",
    "DeploymentProfile",
    "IntelligenceRuntimeOrchestrator",
    "IntelligenceRunResult",
    "WorkspaceService",
    "get_platform_core_coordinator",
    "reset_platform_core_coordinator",
]
