"""
IntelligenceContext — immutable intelligence domain object.

This is the permanent read-side domain object for Venruk.  Every consumer
that needs to answer questions about a scan's intelligence receives an
``IntelligenceContext`` and never touches storage directly.

Design contract
---------------
- **Immutable after construction**: ``frozen=True`` dataclass.  Consumers
  cannot accidentally mutate shared state.
- **Complete**: contains everything needed to answer any intelligence query
  without going back to the store.  Constructed once; used many times.
- **Storage-agnostic**: carries no filesystem paths, no schema versions,
  no JSON structures.  Those are the provider's concern.
- **Gracefully partial**: ``attack_paths_block`` and ``scan_manifest`` may
  be ``None`` for scans that predate GA-1 or GA-4B.  Consumers must check.

Fields
------
scan_result
    The fully reconstructed ScanResult including all findings, scores,
    metadata blocks, and timestamps.

attack_paths_block
    The deserialized ``attack_paths.v1`` block, or ``None`` if absent.
    Contains entrypoints, attack paths, finding_meta, node_locations,
    limits_hit, finding_diagnostics, and analysis_complete.

scan_manifest
    Lightweight summary card for this scan (grade, timestamps, git info),
    or ``None`` if the scan was loaded from a legacy artifact that predates
    the GA-4B store (i.e. loaded directly from cache.json).

store_backend
    Human-readable name of the backend that provided this context
    (e.g. ``"FilesystemStore"``).  For logging and diagnostics only.
    Consumers must not use this to make storage decisions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from venruk.core.models import Finding, ScanResult
    from venruk.intelligence.attack_path_loader import AttackPathsBlock
    from venruk.store._models import ScanManifest


@dataclass(frozen=True)
class IntelligenceContext:
    """
    Immutable intelligence domain object for one scan.

    Construction: use IntelligenceContextProvider.load_latest() or
    IntelligenceContextProvider.load_by_id().  Do not construct directly
    in CLI commands or other consumers.
    """

    # ── Core scan data ────────────────────────────────────────────────────────
    scan_result: "ScanResult"
    """The fully reconstructed ScanResult.  Always present."""

    # ── Intelligence sub-blocks ───────────────────────────────────────────────
    attack_paths_block: "AttackPathsBlock | None"
    """
    Parsed attack_paths.v1 block, or None for pre-GA-1 scans.

    When not None, provides:
      - .attack_paths          — list[AttackPath]
      - .finding_meta          — dict[str, ReachabilityMeta]
      - .entrypoints           — list[Entrypoint]
      - .node_locations        — dict[str, dict]
      - .limits_hit            — dict[str, Any]
      - .finding_diagnostics   — dict[str, FindingDiagnostics]
      - .analysis_complete     — bool
      - .paths_for_finding(id) — list[AttackPath]
    """

    # ── Store metadata ────────────────────────────────────────────────────────
    scan_manifest: "ScanManifest | None"
    """
    Lightweight scan summary from the GA-4B store (grade, git info, etc.).
    None when this context was loaded from a legacy scan that predates the
    Intelligence Store (e.g. directly from cache.json).
    """

    store_backend: str = "unknown"
    """
    Name of the store backend that provided this context.
    For diagnostics and logging only.
    """

    # ── Convenience accessors ─────────────────────────────────────────────────

    @property
    def scan_id(self) -> str:
        return self.scan_result.scan_id

    @property
    def findings(self) -> "list[Finding]":
        return self.scan_result.findings

    @property
    def analysis_complete(self) -> bool:
        """
        Whether the reachability analysis completed without guardrail truncation.

        Reads from the attack_paths_block when available; falls back to
        the scan_result metadata directly; defaults to True.
        """
        if self.attack_paths_block is not None:
            return self.attack_paths_block.analysis_complete
        ap_meta = self.scan_result.metadata.get("attack_paths", {})
        return bool(ap_meta.get("analysis_complete", True))

    @property
    def limits_hit(self) -> dict[str, Any]:
        """GA-3A guardrail flags.  Empty dict when no limits were hit."""
        if self.attack_paths_block is not None:
            return dict(self.attack_paths_block.limits_hit)
        return {}

    @property
    def has_attack_paths(self) -> bool:
        """True when persisted attack paths are available."""
        return (
            self.attack_paths_block is not None
            and not self.attack_paths_block.is_empty
        )

    def attack_paths_for_finding(self, finding_id: str) -> list:
        """Return persisted attack paths for *finding_id*. Empty list if none."""
        if self.attack_paths_block is None:
            return []
        return self.attack_paths_block.paths_for_finding(finding_id)

    def reachability_meta_for(self, finding_id: str) -> "Any | None":
        """Return ReachabilityMeta for *finding_id*, or None."""
        if self.attack_paths_block is None:
            return None
        return self.attack_paths_block.finding_meta.get(finding_id)

    def finding_diagnostics_for(self, finding_id: str) -> "Any | None":
        """Return FindingDiagnostics for *finding_id*, or None."""
        if self.attack_paths_block is None:
            return None
        return self.attack_paths_block.finding_diagnostics.get(finding_id)

    @property
    def grade(self) -> str:
        """Overall grade (from manifest if available, else from ScoreCard)."""
        if self.scan_manifest is not None:
            return self.scan_manifest.grade
        return self.scan_result.scores.grade.value
