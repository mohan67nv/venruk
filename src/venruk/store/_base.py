"""
IntelligenceStore — Abstract Base Class.

This is the permanent public interface for every consumer of stored scan
intelligence: CLI commands, Dashboard, AI Copilot, Enterprise APIs, and
future cloud synchronization layers.

Design contract
---------------
The store abstraction completely decouples *where* intelligence is stored
from *how* it is consumed.  Consumers must never construct file paths,
format JSON, or make database queries directly.  All persistence concerns
live behind this interface.

Supported backends (present and future)
----------------------------------------
  FilesystemStore     — JSON files in ``.venruk/store/``   (GA-4B, this PR)
  PostgreSQLStore     — PostgreSQL via asyncpg              (future GA-4D)
  SupabaseStore       — Supabase REST API                   (future GA-4E)
  S3Store / BlobStore — Object storage backends             (future GA-4D)

Backend selection
-----------------
Backend selection is an implementation detail.  Callers receive an
``IntelligenceStore`` instance from a factory function (``create_store()``,
``discover_store()``) and never import concrete implementations directly.
This guarantees that switching backends requires zero changes in CLI,
Dashboard, AI Copilot, or any other consumer.

Thread safety
-------------
Implementations must ensure that concurrent *reads* are always safe.
Concurrent *writes* must be serialized (e.g. via a process lock or
database transaction).  The specific mechanism is an implementation detail.

Performance requirements
------------------------
  save_scan()    — O(1) in number of scans (writes one file + updates index)
  load_scan()    — O(1) (reads one file by scan_id)
  has_scan()     — O(1) (index lookup or existence check)
  delete_scan()  — O(1) (removes one file + updates index)
  latest_scan()  — O(1) (reads the "latest" pointer)
  list_scans()   — O(N) (returns all index entries)
  read/write manifest and index — O(1)

Error handling
--------------
Implementations must raise exceptions from ``venruk.store.exceptions``.
They must never silently corrupt stored data.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.core.models import ScanResult
    from venruk.store._models import ScanManifest, StoreIndex, StoreManifest


class IntelligenceStore(ABC):
    """
    Abstract base class for all Intelligence Store backends.

    Every method that touches persistence is abstract.  Default concrete
    methods (``supported_versions``, ``current_version``,
    ``needs_upgrade``) provide version-negotiation logic that is
    backend-independent and can be overridden when needed.
    """

    # ── Scan operations ───────────────────────────────────────────────────────

    @abstractmethod
    def save_scan(
        self,
        result: "ScanResult",
        *,
        overwrite: bool = False,
        git_commit: str | None = None,
        git_branch: str | None = None,
    ) -> "ScanManifest":
        """
        Persist *result* in the store and return its ScanManifest.

        Parameters
        ----------
        result:
            The completed ScanResult to persist.  Must have a non-empty
            ``scan_id``.
        overwrite:
            If ``False`` (default) and a scan with the same ``scan_id``
            already exists, raise ``ScanAlreadyExistsError``.
            If ``True``, replace the existing artifact silently.
        git_commit:
            Optional short git SHA to record in the manifest.
        git_branch:
            Optional branch name to record in the manifest.

        Returns
        -------
        ScanManifest
            The manifest created for this scan.  Callers can use it to
            confirm what was stored without re-reading the artifact.

        Raises
        ------
        ScanAlreadyExistsError
            If a scan with the same scan_id exists and ``overwrite=False``.
        StoreWriteError
            If the atomic write fails.
        StoreNotInitializedError
            If the store has not been initialised.
        """
        ...

    @abstractmethod
    def load_scan(self, scan_id: str) -> "ScanResult":
        """
        Load and deserialise the ScanResult for *scan_id*.

        Parameters
        ----------
        scan_id:
            The scan identifier to load.

        Returns
        -------
        ScanResult
            The fully reconstructed ScanResult, including findings,
            scores, and all metadata blocks.

        Raises
        ------
        ScanNotFoundError
            If no scan with *scan_id* exists.
        StoreCorruptedError
            If the artifact fails structural validation.
        StoreNotInitializedError
            If the store has not been initialised.
        """
        ...

    @abstractmethod
    def has_scan(self, scan_id: str) -> bool:
        """
        Return ``True`` if a scan with *scan_id* exists in the store.

        This must be an O(1) operation (index lookup or file existence).

        Parameters
        ----------
        scan_id:
            The scan identifier to test.
        """
        ...

    @abstractmethod
    def delete_scan(self, scan_id: str) -> bool:
        """
        Remove the scan artifact for *scan_id* from the store.

        The store index and "latest" pointer are updated atomically.

        Parameters
        ----------
        scan_id:
            The scan identifier to remove.

        Returns
        -------
        bool
            ``True`` if the scan existed and was removed.
            ``False`` if no scan with *scan_id* was found.

        Raises
        ------
        StoreWriteError
            If the index update fails after successful artifact removal.
        """
        ...

    @abstractmethod
    def latest_scan(self) -> "ScanResult | None":
        """
        Load and return the most-recently saved ScanResult.

        Returns ``None`` if the store is empty (no scans saved yet).
        This must be an O(1) operation.
        """
        ...

    @abstractmethod
    def list_scans(self) -> list["ScanManifest"]:
        """
        Return metadata for every scan in the store, newest-first.

        Returns lightweight ``ScanManifest`` objects, not full
        ``ScanResult`` objects.  Callers that need the full result
        call ``load_scan(manifest.scan_id)`` afterwards.

        This operation is O(N) in the number of stored scans.
        """
        ...

    # ── Manifest and index ────────────────────────────────────────────────────

    @abstractmethod
    def write_manifest(self, manifest: "StoreManifest") -> None:
        """
        Persist the store-level manifest atomically.

        The manifest is the store's identity record.  It is written once
        on ``create_store()`` and updated only during schema migrations.

        Raises
        ------
        StoreWriteError
        """
        ...

    @abstractmethod
    def read_manifest(self) -> "StoreManifest | None":
        """
        Read the store-level manifest.

        Returns ``None`` if the store has not been initialised (no
        manifest file exists).  This distinguishes an uninitialised store
        from a corrupted one.

        Raises
        ------
        StoreCorruptedError
            If the manifest exists but fails structural validation.
        """
        ...

    @abstractmethod
    def write_index(self, index: "StoreIndex") -> None:
        """Persist the store index atomically."""
        ...

    @abstractmethod
    def read_index(self) -> "StoreIndex | None":
        """
        Read the store index.

        Returns ``None`` if the index has not been written yet.
        """
        ...

    # ── Version negotiation ───────────────────────────────────────────────────

    def supported_versions(self) -> frozenset[str]:
        """
        Return the set of store schema versions this backend can read.

        Implementations may override this to declare additional supported
        versions (e.g. after introducing a new version while still
        supporting the old one during a deprecation window).
        """
        from venruk.store._versions import SUPPORTED_STORE_VERSIONS
        return SUPPORTED_STORE_VERSIONS

    def current_version(self) -> str:
        """Return the store schema version that this backend writes."""
        from venruk.store._versions import CURRENT_STORE_VERSION
        return CURRENT_STORE_VERSION

    def needs_upgrade(self) -> bool:
        """
        Return ``True`` if the on-disk store version is older than the
        current version written by this code.

        This is a pure detection method — it does not perform any upgrade.
        Callers (e.g. ``venruk store migrate``) are responsible for acting
        on this information.

        Returns ``False`` if the store has not been initialised (nothing
        to upgrade).
        """
        manifest = self.read_manifest()
        if manifest is None:
            return False
        return manifest.store_version != self.current_version()

    # ── Context manager support ───────────────────────────────────────────────

    def __enter__(self) -> "IntelligenceStore":
        return self

    def __exit__(self, *_: object) -> None:
        pass
