"""
FilesystemStore — the first concrete Intelligence Store implementation.

Stores all scan artifacts as JSON files under ``.venruk/store/``:

    .venruk/store/
    ├── store_manifest.json      # store identity (created once)
    ├── index.json               # list of all scan manifests (newest-first)
    ├── latest                   # text file: current latest scan_id
    └── scans/
        ├── <scan_id>.json       # full scan artifact
        └── ...

Each scan artifact has the structure:

    {
      "artifact_version": "scan_artifact.v1",
      "manifest": { ...ScanManifest.to_dict()... },
      "scan_result": { ...ScanResult.to_dict()... }
    }

Design decisions
----------------
- Scan artifacts are **immutable** once written.  ``save_scan()`` with
  ``overwrite=False`` (the default) raises ``ScanAlreadyExistsError`` if
  the artifact already exists.
- The ``latest`` pointer and ``index.json`` are the only mutable files
  after store creation.  Both are updated atomically after every
  ``save_scan()`` / ``delete_scan()``.
- All writes go through ``StoreWriter`` (which uses ``atomic_write_text``).
  The store can never be left in a partially-written state.
- ``ScanResult.to_dict()`` / ``ScanResult.from_dict()`` are the only
  serialisation methods used.  No duplication of serialisation logic.
- The store is backend-agnostic at the ABC level.  Future PostgreSQLStore
  and SupabaseStore can be added without changing this class.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.store._base import IntelligenceStore
from venruk.store._managers import IndexManager, ManifestManager
from venruk.store._models import ScanManifest, StoreIndex, StoreManifest
from venruk.store._scan_cache import ScanArtifactCache
from venruk.store._reader import StoreReader
from venruk.store._versions import (
    CURRENT_SCAN_ARTIFACT_VERSION,
    SCANS_DIR_NAME,
    STORE_LATEST_FILENAME,
    SUPPORTED_STORE_VERSIONS,
)
from venruk.store._writer import StoreWriter
from venruk.store.exceptions import (
    ScanAlreadyExistsError,
    ScanNotFoundError,
    StoreAccessDeniedError,
    StoreNotInitializedError,
)
from venruk.trust.identity import IdentityContext, Permission, RBACContext

if TYPE_CHECKING:
    from venruk.core.models import ScanResult


class FilesystemStore(IntelligenceStore):
    """
    JSON-file-backed Intelligence Store implementation.

    Parameters
    ----------
    store_root:
        Path to the ``.venruk/store/`` directory.  Must exist before
        calling ``save_scan()`` etc.; use ``FilesystemStore.init()``
        or ``create_store()`` to initialise it.

    Usage
    -----
    ::

        store = FilesystemStore.init(project_root)
        manifest = store.save_scan(result)
        result = store.load_scan(manifest.scan_id)
        scans = store.list_scans()

    Or as a context manager::

        with FilesystemStore.from_project(project_root) as store:
            store.save_scan(result)
    """

    def __init__(self, store_root: Path) -> None:
        self._root = store_root
        self._scans_dir = store_root / SCANS_DIR_NAME
        self._latest_path = store_root / STORE_LATEST_FILENAME
        self._manifest_mgr = ManifestManager(store_root)
        self._index_mgr = IndexManager(store_root, self._latest_path)
        self._read_identity: IdentityContext | None = None
        self._scan_cache: ScanArtifactCache[Any] = ScanArtifactCache(max_entries=32)

    def bind_identity(self, identity: IdentityContext | None) -> None:
        """Bind TF-3 identity for read operations (W-E6)."""
        self._read_identity = identity

    def _enforce_read_access(self, resource_tenant: str | None = None) -> None:
        if self._read_identity is None:
            return
        rbac = RBACContext()
        if not rbac.check(self._read_identity, Permission.SCAN_READ):
            raise StoreAccessDeniedError(
                f"Missing permission {Permission.SCAN_READ.value} for store read"
            )
        if resource_tenant and self._read_identity.tenant_id != resource_tenant:
            raise StoreAccessDeniedError(
                f"Tenant mismatch: {self._read_identity.tenant_id} vs {resource_tenant}"
            )

    # ── Factory methods ───────────────────────────────────────────────────────

    @classmethod
    def init(
        cls,
        project_root: Path,
        *,
        engine_version: str = "0.1.0",
    ) -> "FilesystemStore":
        """
        Initialise a new store at ``project_root/.venruk/store/``.

        Creates all required directories and the store manifest.  Safe to
        call on an already-initialised store (idempotent — does not
        overwrite existing manifests).

        Parameters
        ----------
        project_root:
            Repository root.
        engine_version:
            Venruk engine version performing the initialisation.

        Returns
        -------
        FilesystemStore
            A ready-to-use store instance.
        """
        from venruk.store._versions import VENRUK_DIR_NAME, STORE_DIR_NAME
        store_root = project_root / VENRUK_DIR_NAME / STORE_DIR_NAME
        StoreWriter.ensure_dir(store_root)
        StoreWriter.ensure_dir(store_root / SCANS_DIR_NAME)
        store = cls(store_root)
        if not store._manifest_mgr.exists():
            store._manifest_mgr.create(
                root_path=str(project_root),
                engine_version=engine_version,
            )
        return store

    @classmethod
    def from_project(cls, project_root: Path) -> "FilesystemStore":
        """
        Open an existing store at ``project_root/.venruk/store/``.

        Does NOT initialise — use ``init()`` for first-time setup.

        Raises ``StoreNotInitializedError`` if the store has not been
        initialised (manifest is absent).
        """
        from venruk.store._versions import VENRUK_DIR_NAME, STORE_DIR_NAME
        store_root = project_root / VENRUK_DIR_NAME / STORE_DIR_NAME
        store = cls(store_root)
        if not store._manifest_mgr.exists():
            raise StoreNotInitializedError(
                f"No Intelligence Store found at '{store_root}'. "
                "Run `venruk store init` to initialise."
            )
        return store

    # ── Scan operations ───────────────────────────────────────────────────────

    def save_scan(
        self,
        result: "ScanResult",
        *,
        overwrite: bool = False,
        git_commit: str | None = None,
        git_branch: str | None = None,
    ) -> ScanManifest:
        self._require_initialized()

        artifact_path = self._scan_path(result.scan_id)
        if artifact_path.exists() and not overwrite:
            raise ScanAlreadyExistsError(result.scan_id)

        from venruk import __version__
        manifest = ScanManifest.from_scan_result(
            result,
            engine_version=__version__,
            git_commit=git_commit,
            git_branch=git_branch,
        )

        artifact: dict[str, Any] = {
            "artifact_version": CURRENT_SCAN_ARTIFACT_VERSION,
            "manifest": manifest.to_dict(),
            "scan_result": result.to_dict(),
        }
        integrity_hash = StoreWriter.write_json_with_integrity(artifact_path, artifact)
        self._index_mgr.add(manifest)

        try:
            from venruk.trust.audit import AuditEmitter, FilesystemAuditSink, AuditEvent
            from datetime import UTC, datetime

            audit_path = self._root / "audit.jsonl"
            emitter = AuditEmitter(FilesystemAuditSink(audit_path))
            emitter.scan_created(
                result.scan_id,
                metadata={"integrity_hash": integrity_hash, "engine_version": __version__},
            )
        except Exception:
            pass

        self._scan_cache.invalidate(result.scan_id)
        return manifest

    def load_scan(self, scan_id: str) -> "ScanResult":
        self._require_initialized()
        self._enforce_read_access()
        cached = self._scan_cache.get(scan_id)
        if cached is not None:
            return cached
        artifact_path = self._scan_path(scan_id)
        if not artifact_path.exists():
            raise ScanNotFoundError(scan_id)
        result = StoreReader.read_scan_artifact(artifact_path)
        self._scan_cache.put(scan_id, result)
        return result

    def has_scan(self, scan_id: str) -> bool:
        return self._scan_path(scan_id).exists()

    def delete_scan(self, scan_id: str) -> bool:
        self._require_initialized()
        artifact_path = self._scan_path(scan_id)
        if not artifact_path.exists():
            return False
        artifact_path.unlink()
        self._index_mgr.remove(scan_id)
        self._scan_cache.invalidate(scan_id)
        return True

    def latest_scan(self) -> "ScanResult | None":
        self._require_initialized()
        self._enforce_read_access()
        scan_id = self._index_mgr.latest_scan_id()
        if scan_id is None:
            return None
        if not self.has_scan(scan_id):
            return None
        return self.load_scan(scan_id)

    def list_scans(self) -> list[ScanManifest]:
        self._require_initialized()
        self._enforce_read_access()
        return self._index_mgr.load().entries

    # ── Manifest and index ────────────────────────────────────────────────────

    def write_manifest(self, manifest: StoreManifest) -> None:
        StoreWriter.write_json(self._manifest_mgr.path, manifest.to_dict())

    def read_manifest(self) -> StoreManifest | None:
        return self._manifest_mgr.load_or_none()

    def write_index(self, index: StoreIndex) -> None:
        self._index_mgr.save(index)

    def read_index(self) -> StoreIndex | None:
        index = self._index_mgr.load()
        return index if index.entries else index  # always return object (may be empty)

    # ── Store properties ──────────────────────────────────────────────────────

    @property
    def root(self) -> Path:
        """Path to the ``.venruk/store/`` directory."""
        return self._root

    @property
    def scans_dir(self) -> Path:
        """Path to the ``scans/`` sub-directory."""
        return self._scans_dir

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _scan_path(self, scan_id: str) -> Path:
        return self._scans_dir / f"{scan_id}.json"

    def _require_initialized(self) -> None:
        if not self._manifest_mgr.exists():
            raise StoreNotInitializedError(
                f"Intelligence Store at '{self._root}' is not initialised. "
                "Call FilesystemStore.init() or create_store() first."
            )
