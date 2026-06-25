"""
Intelligence Store schema version constants and negotiation utilities.

Separated from ``venruk.core.versions`` because the store versioning
lifecycle (upgrade, migration, deprecation) is independent of the core
serialization contract versioning.

Version format: ``store.vN`` for the store envelope.
"""
from __future__ import annotations

# ── Store envelope versions ───────────────────────────────────────────────────

STORE_V1: str = "store.v1"
"""Initial Intelligence Store schema version (GA-4B)."""

SCAN_ARTIFACT_V1: str = "scan_artifact.v1"
"""Schema version for per-scan JSON artifacts stored in scans/<id>.json."""

SCAN_MANIFEST_V1: str = "scan_manifest.v1"
"""Schema version for the per-scan metadata (ScanManifest)."""

STORE_MANIFEST_V1: str = "store_manifest.v1"
"""Schema version for the store-level manifest (StoreManifest)."""

STORE_INDEX_V1: str = "store_index.v1"
"""Schema version for the store-level index (StoreIndex)."""

# ── Supported versions ────────────────────────────────────────────────────────

SUPPORTED_STORE_VERSIONS: frozenset[str] = frozenset({STORE_V1})
SUPPORTED_SCAN_ARTIFACT_VERSIONS: frozenset[str] = frozenset({SCAN_ARTIFACT_V1})
SUPPORTED_SCAN_MANIFEST_VERSIONS: frozenset[str] = frozenset({SCAN_MANIFEST_V1})
SUPPORTED_STORE_MANIFEST_VERSIONS: frozenset[str] = frozenset({STORE_MANIFEST_V1})
SUPPORTED_STORE_INDEX_VERSIONS: frozenset[str] = frozenset({STORE_INDEX_V1})

# ── Current versions (written by this code) ───────────────────────────────────

CURRENT_STORE_VERSION: str = STORE_V1
CURRENT_SCAN_ARTIFACT_VERSION: str = SCAN_ARTIFACT_V1
CURRENT_SCAN_MANIFEST_VERSION: str = SCAN_MANIFEST_V1
CURRENT_STORE_MANIFEST_VERSION: str = STORE_MANIFEST_V1
CURRENT_STORE_INDEX_VERSION: str = STORE_INDEX_V1

# ── Directory / file name constants ──────────────────────────────────────────

STORE_DIR_NAME: str = "store"
"""Sub-directory inside .venruk/ that owns the Intelligence Store."""

STORE_MANIFEST_FILENAME: str = "store_manifest.json"
STORE_INDEX_FILENAME: str = "index.json"
STORE_LATEST_FILENAME: str = "latest"
SCANS_DIR_NAME: str = "scans"
VENRUK_DIR_NAME: str = ".venruk"
