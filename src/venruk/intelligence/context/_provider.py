"""
IntelligenceContextProvider — the permanent read architecture entry point.

This is the sole component that bridges the storage layer (IntelligenceStore)
and the intelligence domain (IntelligenceContext).  It is the boundary beyond
which all storage concerns disappear:

    Consumer
        ↓  calls load_latest() / load_by_id()
    IntelligenceContextProvider
        ↓  calls store.load_scan() / store.list_scans()
    IntelligenceStore (interface)
        ↓  reads artifacts
    FilesystemStore / PostgreSQLStore / SupabaseStore / ...

Consumer contract
-----------------
Consumers call one of:
    provider.load_latest()                → ContextLoadResult
    provider.load_by_id(scan_id)          → ContextLoadResult
    provider.list_scans()                 → list[ScanManifest]

They receive a ``ContextLoadResult`` and check its status before using the
context.  The provider never raises on expected failure modes (store not
initialised, missing scan, corrupt artifact).

Provider guarantees
-------------------
1. No filesystem paths, JSON structures, or schema versions leak through.
2. ``IntelligenceContext`` is always frozen (immutable) on return.
3. ``attack_paths_block`` is deserialized from ``ScanResult.metadata`` using
   the canonical ``load_attack_paths_block()`` — never re-implemented here.
4. ``scan_manifest`` is populated from the store index when available.
5. ``store_backend`` records the backend name for diagnostics.
6. All reconstruction is O(N) in number of findings.
7. Provider is constructed with a specific ``IntelligenceStore`` instance so
   backend is an immutable dependency, not a global.

Error handling
--------------
The provider uses a typed result object (``ContextLoadResult``) rather than
raising exceptions for expected failure modes.  This keeps CLI command code
clean: a simple ``if result.ok`` check instead of try/except boilerplate.

Unexpected errors (corrupt artifacts, unsupported schema versions) are
re-raised as ``StoreCorruptedError`` or ``UnsupportedStoreVersionError``
so the CLI can surface them with a clear error message.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.intelligence.attack_path_loader import AttackPathsBlock
    from venruk.intelligence.context._context import IntelligenceContext
    from venruk.store._base import IntelligenceStore
    from venruk.store._models import ScanManifest


class ContextLoadStatus(str, Enum):
    """Status code for a ContextLoadResult."""

    OK = "ok"
    """Context was loaded successfully."""

    STORE_NOT_INITIALIZED = "store_not_initialized"
    """The store has not been initialised at the given path."""

    SCAN_NOT_FOUND = "scan_not_found"
    """The requested scan_id does not exist in the store."""

    STORE_EMPTY = "store_empty"
    """The store exists but contains no scans."""

    CORRUPT = "corrupt"
    """The artifact failed structural validation."""

    UNSUPPORTED_VERSION = "unsupported_version"
    """The artifact was written by a newer tool version."""


@dataclass(frozen=True)
class ContextLoadResult:
    """
    Typed result returned by ``IntelligenceContextProvider`` load methods.

    Callers check ``result.ok`` (or ``result.status``) before accessing
    ``result.context``.  The provider never raises on expected failure modes.

    Attributes
    ----------
    status:
        ``ContextLoadStatus`` enum value.
    context:
        The ``IntelligenceContext``, or ``None`` if loading failed.
    message:
        Human-readable explanation for failures.  Empty string on success.
    scan_id:
        The scan_id that was requested (for error messages).
    """

    status: ContextLoadStatus
    context: "IntelligenceContext | None" = None
    message: str = ""
    scan_id: str = ""

    @property
    def ok(self) -> bool:
        return self.status == ContextLoadStatus.OK

    @classmethod
    def success(cls, context: "IntelligenceContext") -> "ContextLoadResult":
        return cls(status=ContextLoadStatus.OK, context=context, scan_id=context.scan_id)

    @classmethod
    def not_initialized(cls, message: str = "") -> "ContextLoadResult":
        return cls(status=ContextLoadStatus.STORE_NOT_INITIALIZED, message=message)

    @classmethod
    def not_found(cls, scan_id: str) -> "ContextLoadResult":
        return cls(
            status=ContextLoadStatus.SCAN_NOT_FOUND,
            message=f"Scan '{scan_id}' not found in store",
            scan_id=scan_id,
        )

    @classmethod
    def empty(cls) -> "ContextLoadResult":
        return cls(
            status=ContextLoadStatus.STORE_EMPTY,
            message="No scans found in the Intelligence Store. "
                    "Run `venruk scan` first.",
        )

    @classmethod
    def corrupt(cls, message: str) -> "ContextLoadResult":
        return cls(status=ContextLoadStatus.CORRUPT, message=message)

    @classmethod
    def unsupported_version(cls, message: str) -> "ContextLoadResult":
        return cls(status=ContextLoadStatus.UNSUPPORTED_VERSION, message=message)


class IntelligenceContextProvider:
    """
    Loads intelligence contexts from any IntelligenceStore backend.

    This is the sole read-layer service that consumers depend on.  It is
    constructed with an ``IntelligenceStore`` instance (injected) and
    never creates store instances internally.  This makes it fully
    testable: tests inject a mock store and verify provider behaviour
    without touching the filesystem.

    Parameters
    ----------
    store:
        Any ``IntelligenceStore`` implementation.  Injected by the
        caller (typically ``StoreFactory.resolve()``) so that the
        provider is backend-agnostic.

    Usage
    -----
    ::

        from venruk.store import StoreFactory
        from venruk.intelligence.context import IntelligenceContextProvider

        store = StoreFactory.resolve(project_root)
        provider = IntelligenceContextProvider(store)

        result = provider.load_latest()
        if not result.ok:
            console.print(result.message)
            return

        ctx = result.context
        paths = ctx.attack_paths_for_finding(finding_id)
    """

    def __init__(self, store: "IntelligenceStore") -> None:
        self._store = store
        # Reflect the concrete class name for context.store_backend
        self._backend_name = type(store).__name__

    # ── Public API ─────────────────────────────────────────────────────────────

    def load_latest(self) -> ContextLoadResult:
        """
        Load the most-recently saved scan and return its context.

        Returns ``ContextLoadResult.empty()`` if no scans exist.
        Never raises on expected failure modes.
        """
        from venruk.store.exceptions import (
            StoreCorruptedError,
            StoreNotInitializedError,
            UnsupportedStoreVersionError,
        )

        try:
            scan_result = self._store.latest_scan()
        except StoreNotInitializedError as exc:
            return ContextLoadResult.not_initialized(str(exc))
        except StoreCorruptedError as exc:
            return ContextLoadResult.corrupt(str(exc))
        except UnsupportedStoreVersionError as exc:
            return ContextLoadResult.unsupported_version(str(exc))

        if scan_result is None:
            return ContextLoadResult.empty()

        manifest = self._get_manifest_for(scan_result.scan_id)
        context = self._build_context(scan_result, manifest)
        return ContextLoadResult.success(context)

    def load_by_id(self, scan_id: str) -> ContextLoadResult:
        """
        Load the scan with *scan_id* and return its context.

        Returns typed error results for missing, corrupt, or
        version-incompatible scans — never raises for expected failures.
        """
        from venruk.store.exceptions import (
            ScanNotFoundError,
            StoreCorruptedError,
            StoreNotInitializedError,
            UnsupportedStoreVersionError,
        )

        try:
            scan_result = self._store.load_scan(scan_id)
        except StoreNotInitializedError as exc:
            return ContextLoadResult.not_initialized(str(exc))
        except ScanNotFoundError:
            return ContextLoadResult.not_found(scan_id)
        except StoreCorruptedError as exc:
            return ContextLoadResult.corrupt(str(exc))
        except UnsupportedStoreVersionError as exc:
            return ContextLoadResult.unsupported_version(str(exc))

        manifest = self._get_manifest_for(scan_id)
        context = self._build_context(scan_result, manifest)
        return ContextLoadResult.success(context)

    def list_scans(self) -> "list[ScanManifest]":
        """
        Return summary metadata for all scans, newest-first.

        Returns an empty list if the store is empty or uninitialised.
        Never raises.
        """
        try:
            return self._store.list_scans()
        except Exception:
            return []

    def has_scan(self, scan_id: str) -> bool:
        """Return True if *scan_id* exists in the store."""
        try:
            return self._store.has_scan(scan_id)
        except Exception:
            return False

    # ── Internal helpers ───────────────────────────────────────────────────────

    def _build_context(
        self,
        scan_result: object,
        manifest: "ScanManifest | None",
    ) -> "IntelligenceContext":
        """
        Reconstruct a complete IntelligenceContext from a ScanResult.

        This is the sole place where ``load_attack_paths_block()`` is
        called.  No other component should call it directly.
        """
        from venruk.intelligence.attack_path_loader import load_attack_paths_block
        from venruk.intelligence.context._context import IntelligenceContext
        from venruk.core.models import ScanResult

        result: ScanResult = scan_result  # type: ignore[assignment]
        attack_paths_block = load_attack_paths_block(result.metadata)

        return IntelligenceContext(
            scan_result=result,
            attack_paths_block=attack_paths_block,
            scan_manifest=manifest,
            store_backend=self._backend_name,
        )

    def _get_manifest_for(self, scan_id: str) -> "ScanManifest | None":
        """
        Try to retrieve the ScanManifest from the store index for *scan_id*.
        Returns None if not available (graceful degradation for legacy scans).
        """
        try:
            idx = self._store.read_index()
            if idx is not None:
                return idx.get(scan_id)
        except Exception:
            pass
        return None
