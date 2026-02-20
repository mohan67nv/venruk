"""
Canonical schema version registry for Venruk serialization contracts.

Every schema version string used in to_dict() / from_dict() / metadata blocks
is defined here as a typed constant.  Callers import from this module instead
of embedding bare strings.

Version format: ``<domain>.<vN>``

Bump the minor segment (v1 → v2) only on backward-incompatible changes.
Additive-only changes (new optional keys) do NOT require a version bump.

Supported-version sets list every schema version that the current code can
read.  A version is removed from the supported set only when the migration
path is documented and the deprecation period has passed.

Forward compatibility: unknown keys encountered during from_dict() are
silently ignored — they may have been written by a newer tool version.
Missing optional keys are filled from documented defaults.

See docs/GA4_PERSISTENT_INTELLIGENCE_CLI_ARCHITECTURE.md §11 for the full
versioning strategy.
"""

from __future__ import annotations

# ── Scan result envelope ──────────────────────────────────────────────────────

SCAN_RESULT_V1: str = "scan_result.v1"
"""Top-level ScanResult serialization envelope (to_dict / from_dict)."""

FINDING_V1: str = "finding.v1"
"""Finding serialization schema (to_dict / from_dict)."""

# ── Intelligence metadata blocks ──────────────────────────────────────────────

ATTACK_PATHS_V1: str = "attack_paths.v1"
"""Attack-path persistence block inside ScanResult.metadata (GA-1/GA-1.1/GA-3A)."""

REACHABILITY_V2: str = "reachability.v2"
"""Reachability analysis metadata written into Finding.metadata["reachability"]."""

RISK_ATTRIBUTION_V1: str = "risk_attribution_v2.v1"
"""Risk attribution metadata block (P1.1c)."""

OWNERSHIP_V1: str = "ownership.v1"
"""Ownership metadata block (P0.6a)."""

SCAN_MANIFEST_V1: str = "scan_manifest.v1"
"""Future GA-4 scan manifest schema (not yet written)."""

# ── Supported-version sets ────────────────────────────────────────────────────
# Used by is_supported_version() in serialization.py.

SUPPORTED_SCAN_RESULT_VERSIONS: frozenset[str] = frozenset(
    {SCAN_RESULT_V1}
)

SUPPORTED_FINDING_VERSIONS: frozenset[str] = frozenset(
    {FINDING_V1}
)

SUPPORTED_ATTACK_PATHS_VERSIONS: frozenset[str] = frozenset(
    {ATTACK_PATHS_V1}
)

SUPPORTED_REACHABILITY_VERSIONS: frozenset[str] = frozenset(
    {REACHABILITY_V2}
)

# ── Current intelligence schema version ──────────────────────────────────────
# Bumped when the combined persisted intelligence contract changes in a
# backward-incompatible way.  GA-4 introduces 4.0 (not yet active).

CURRENT_INTELLIGENCE_SCHEMA: str = "3.0"
