"""
Scan orchestrator — backward-compatible wrapper around ScanService.

Phase 1 migration
-----------------
The monolithic Orchestrator has been replaced by a staged ScanPipeline
coordinated by ScanService.  This class is kept as a thin delegation
wrapper so that all existing CLI commands, tests, and external callers
that construct an Orchestrator continue to work without any changes.

Architecture after Phase 1
---------------------------
  Orchestrator.run()
      └─► ScanService.scan()
              └─► ScanPipeline([DiscoveryStage, ScannerStage]).execute()
                      ├─ DiscoveryStage   (project discovery, caching, ignores)
                      └─ ScannerStage     (plugin loading, parallel scan, dedup)
              └─► (graph / enrichment / risk / scoring — Phase 2 stages TBD)

Backward-compat attributes
--------------------------
  orchestrator._manifest   Set from service.last_manifest after each scan.
  orchestrator.graph       Set from service.last_graph after each scan.

These attributes are accessed by some existing CLI commands (e.g. scan.py
reads _manifest, graph.py builds its own KnowledgeGraph).  They will be
replaced by proper ScanSession persistence in Phase 4.
"""

from __future__ import annotations

from pathlib import Path

from codecto.core.config import CodeCTOConfig, load_config
from codecto.core.models import ProjectManifest, ScanMode, ScanResult
from codecto.plugins.registry import PluginRegistry, get_registry
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class Orchestrator:
    """
    Backward-compatible scan coordinator.

    Delegates all work to ScanService.  New code should use ScanService
    directly; this class exists only to avoid breaking existing callers.

    Usage (unchanged from before)::

        result = Orchestrator(root_path=Path("/my/project")).run(
            profile="security",
            scan_mode=ScanMode.FULL,
        )
    """

    def __init__(
        self,
        root_path: Path | None = None,
        config: CodeCTOConfig | None = None,
    ) -> None:
        self.root_path = root_path or Path.cwd()
        self.config = config or load_config(self.root_path)
        self.registry: PluginRegistry = get_registry()

        # Populated after run() for backward-compat attribute access
        self._manifest: ProjectManifest | None = None
        self.graph = None  # type: ignore[assignment]

    def run(
        self,
        modules: list[str] | None = None,
        profile: str | None = None,
        scan_mode: ScanMode = ScanMode.QUICK,
        changed_only: bool = False,
        ai_filter: bool = False,
    ) -> ScanResult:
        """
        Execute a full scan and return aggregated results.

        All parameters and return values are identical to the pre-Phase-1
        implementation.  Internally the call is delegated to ScanService.

        Args:
            modules:      Explicit list of scanner names.  Overrides profile.
            profile:      Scan profile name (developer / security / devops …).
            scan_mode:    Quick, full, changed, PR, or watch mode.
            changed_only: Restrict scanning to git-changed files.
            ai_filter:    Enable AI-based false-positive filtering.

        Returns:
            ScanResult with findings, scores, metadata, and timing.
        """
        from codecto.app.scan_service import ScanService

        service = ScanService(
            root_path=self.root_path,
            config=self.config,
            registry=self.registry,
        )

        result = service.scan(
            modules=modules,
            profile=profile,
            scan_mode=scan_mode,
            changed_only=changed_only,
            ai_filter=ai_filter,
        )

        # Populate backward-compat attributes so CLI commands that access
        # orchestrator._manifest or orchestrator.graph still work.
        self._manifest = service.last_manifest
        self.graph = service.last_graph

        return result
