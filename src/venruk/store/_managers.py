"""
ManifestManager and IndexManager — service objects for store metadata lifecycle.

These managers encapsulate the read/write/validate lifecycle of the two
store-level metadata files (``store_manifest.json`` and ``index.json``).
They use ``StoreWriter`` for atomic writes and ``StoreReader`` for
validated reads, and never touch the filesystem directly.

ManifestManager
    Owns ``store_manifest.json``.  Created once on ``create_store()`` and
    updated only during schema migrations.  Provides ``create()``,
    ``load()``, ``exists()``, and ``validate()`` operations.

IndexManager
    Owns ``index.json``.  Updated atomically after every ``save_scan()``
    and ``delete_scan()``.  Provides ``load()``, ``save()``, ``add()``,
    ``remove()``, ``get()``, and ``latest()`` operations.
"""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

from venruk.store._models import StoreIndex, StoreManifest
from venruk.store._reader import StoreReader
from venruk.store._versions import (
    CURRENT_STORE_MANIFEST_VERSION,
    CURRENT_STORE_VERSION,
    STORE_INDEX_FILENAME,
    STORE_MANIFEST_FILENAME,
)
from venruk.store._writer import StoreWriter
from venruk.store.exceptions import ManifestError

if TYPE_CHECKING:
    from venruk.store._models import ScanManifest


class ManifestManager:
    """
    Owns the store-level manifest (``store_manifest.json``).

    The manifest records the store's identity — schema version, creation
    time, engine version, and root path.  It is written once and read
    many times.  No intelligence data lives here.

    Parameters
    ----------
    store_root:
        The ``.venruk/store/`` directory.
    """

    def __init__(self, store_root: Path) -> None:
        self._path = store_root / STORE_MANIFEST_FILENAME

    @property
    def path(self) -> Path:
        return self._path

    def exists(self) -> bool:
        """Return ``True`` if a manifest file is present on disk."""
        return self._path.exists()

    def create(
        self,
        *,
        root_path: str = "",
        engine_version: str = "0.1.0",
    ) -> StoreManifest:
        """
        Create and persist a fresh store manifest.

        Parameters
        ----------
        root_path:
            Absolute path of the project root.
        engine_version:
            Venruk version that is initialising the store.

        Returns
        -------
        StoreManifest
            The newly created and persisted manifest.
        """
        manifest = StoreManifest(
            schema_version=CURRENT_STORE_MANIFEST_VERSION,
            store_version=CURRENT_STORE_VERSION,
            created_at=datetime.now(UTC),
            engine_version=engine_version,
            root_path=root_path,
        )
        StoreWriter.write_json(self._path, manifest.to_dict())
        return manifest

    def load(self) -> StoreManifest:
        """
        Load and return the store manifest.

        Raises ``ManifestError`` if the file does not exist.
        Raises ``StoreCorruptedError`` if it contains invalid data.
        """
        return StoreReader.read_store_manifest(self._path)

    def load_or_none(self) -> StoreManifest | None:
        """Return the manifest or ``None`` if it does not exist."""
        if not self.exists():
            return None
        return self.load()

    def validate(self) -> bool:
        """
        Return ``True`` if the manifest exists and is structurally valid.
        Does not raise — intended for health-check callers.
        """
        try:
            self.load()
            return True
        except Exception:
            return False


class IndexManager:
    """
    Owns the store index (``index.json``).

    The index is a flat list of ``ScanManifest`` summaries for every scan
    in the store, ordered newest-first.  It is the authoritative source for
    ``list_scans()`` and ``latest_scan()``.

    Every mutation (``add``, ``remove``) reloads the current index from
    disk, applies the change, and atomically persists the result.  This
    keeps the on-disk index consistent even after concurrent reads.

    Parameters
    ----------
    store_root:
        The ``.venruk/store/`` directory.
    latest_path:
        Path to the ``latest`` pointer file.
    """

    def __init__(self, store_root: Path, latest_path: Path) -> None:
        self._path = store_root / STORE_INDEX_FILENAME
        self._latest_path = latest_path

    @property
    def path(self) -> Path:
        return self._path

    def load(self) -> StoreIndex:
        """
        Load the index from disk.

        Returns an empty ``StoreIndex`` if the file does not yet exist.
        """
        return StoreReader.read_store_index(self._path)

    def save(self, index: StoreIndex) -> None:
        """Persist *index* atomically."""
        StoreWriter.write_json(self._path, index.to_dict())

    def add(self, manifest: "ScanManifest") -> None:
        """
        Add *manifest* to the index and update the ``latest`` pointer.

        The index is read-modify-written under a file lock to prevent
        concurrent ``save_scan`` calls from racing on the index.
        """
        import fcntl

        self._path.parent.mkdir(parents=True, exist_ok=True)
        if not self._path.exists():
            StoreWriter.write_json(self._path, StoreIndex().to_dict())

        with open(self._path, "r+", encoding="utf-8") as fh:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            try:
                fh.seek(0)
                index = StoreReader.read_store_index_from_file(fh) or StoreIndex()
                index.add(manifest)
                fh.seek(0)
                fh.truncate()
                StoreWriter._write_json_to_file(fh, index.to_dict())
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        self._update_latest(manifest.scan_id)

    def remove(self, scan_id: str) -> bool:
        """
        Remove the entry for *scan_id* and update the ``latest`` pointer.

        Returns ``True`` if an entry was removed.  The ``latest`` pointer
        is recalculated from the remaining entries.
        """
        index = self.load()
        removed = index.remove(scan_id)
        if removed:
            self.save(index)
            new_latest = index.latest
            if new_latest:
                self._update_latest(new_latest.scan_id)
            elif self._latest_path.exists():
                self._latest_path.unlink(missing_ok=True)
        return removed

    def get_manifest(self, scan_id: str) -> "ScanManifest | None":
        """Return the manifest for *scan_id* or ``None``."""
        return self.load().get(scan_id)

    def latest_scan_id(self) -> str | None:
        """Return the latest scan_id from the pointer file."""
        return StoreReader.read_latest_scan_id(self._latest_path)

    def _update_latest(self, scan_id: str) -> None:
        StoreWriter.write_text(self._latest_path, scan_id)
