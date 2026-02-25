"""
Venruk Intelligence Store.

The Intelligence Store is the permanent persistence layer for all scan
intelligence.  It decouples scan generation from scan consumption:
every CLI command, Dashboard panel, AI Copilot query, and future
Enterprise API reads through this abstraction rather than touching
``cache.json``, raw JSON reports, or any other file directly.

Public API
----------
Backend-agnostic interface:
    IntelligenceStore   — Abstract Base Class for all backends

Concrete implementation (GA-4B):
    FilesystemStore     — JSON-file backend under .venruk/store/

Data models:
    ScanManifest        — Lightweight metadata for one scan (per-scan summary)
    StoreManifest       — Store-level identity metadata
    StoreIndex          — Ordered list of all ScanManifest entries

Service objects:
    StoreWriter         — Atomic write layer (uses fsync + os.replace)
    StoreReader         — Validated deserialization layer
    ManifestManager     — Owns store_manifest.json lifecycle
    IndexManager        — Owns index.json + latest pointer lifecycle

Discovery functions:
    discover_store()    — Walk up from cwd to find an existing store
    create_store()      — Initialise a new store
    is_store_initialized() — Check if a store exists at a path
    get_or_create_store()  — Open or create as needed
    open_store()        — Open an existing store

Exceptions:
    StoreError                  — Base for all store errors
    StoreNotInitializedError
    StoreCorruptedError
    ScanNotFoundError
    ScanAlreadyExistsError
    UnsupportedStoreVersionError
    StoreWriteError
    ManifestError

Version constants:
    STORE_V1, SCAN_ARTIFACT_V1, SCAN_MANIFEST_V1, STORE_MANIFEST_V1,
    STORE_INDEX_V1, CURRENT_STORE_VERSION, SUPPORTED_STORE_VERSIONS

See docs/GA4_PERSISTENT_INTELLIGENCE_CLI_ARCHITECTURE.md for the full
architecture design and future roadmap.
"""

from venruk.store._base import IntelligenceStore
from venruk.store._factory import StoreFactory
from venruk.store._filesystem import FilesystemStore
from venruk.store._models import ScanManifest, StoreIndex, StoreManifest
from venruk.store._writer import StoreWriter
from venruk.store._reader import StoreReader
from venruk.store._managers import IndexManager, ManifestManager
from venruk.store._discovery import (
    create_store,
    discover_store,
    get_or_create_store,
    is_store_initialized,
    open_store,
)
from venruk.store._versions import (
    CURRENT_STORE_VERSION,
    SCAN_ARTIFACT_V1,
    SCAN_MANIFEST_V1,
    STORE_INDEX_V1,
    STORE_MANIFEST_V1,
    STORE_V1,
    SUPPORTED_STORE_VERSIONS,
)
from venruk.store.exceptions import (
    ManifestError,
    ScanAlreadyExistsError,
    ScanNotFoundError,
    StoreCorruptedError,
    StoreError,
    StoreNotInitializedError,
    StoreWriteError,
    UnsupportedStoreVersionError,
)

__all__ = [
    # ABC
    "IntelligenceStore",
    # Factory
    "StoreFactory",
    # Concrete
    "FilesystemStore",
    # Models
    "ScanManifest",
    "StoreManifest",
    "StoreIndex",
    # Services
    "StoreWriter",
    "StoreReader",
    "ManifestManager",
    "IndexManager",
    # Discovery
    "create_store",
    "discover_store",
    "get_or_create_store",
    "is_store_initialized",
    "open_store",
    # Versions
    "STORE_V1",
    "SCAN_ARTIFACT_V1",
    "SCAN_MANIFEST_V1",
    "STORE_MANIFEST_V1",
    "STORE_INDEX_V1",
    "CURRENT_STORE_VERSION",
    "SUPPORTED_STORE_VERSIONS",
    # Exceptions
    "StoreError",
    "StoreNotInitializedError",
    "StoreCorruptedError",
    "ScanNotFoundError",
    "ScanAlreadyExistsError",
    "UnsupportedStoreVersionError",
    "StoreWriteError",
    "ManifestError",
]
