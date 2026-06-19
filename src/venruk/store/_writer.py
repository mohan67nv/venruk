"""
StoreWriter — atomic filesystem write layer for the Intelligence Store.

All writes to ``.venruk/store/`` go through this class.  No caller
writes files directly.  Every write uses the atomic write helper from
``venruk.reports._write`` to guarantee that the store is never left in
a partially-written state after a crash, SIGKILL, or disk-full condition.

Write algorithm (same as V1-2 report writers)
---------------------------------------------
1. Serialise the payload to a JSON string.
2. Write to ``<target>.tmp`` in the same directory.
3. flush() + fsync() — ensure bytes reach disk.
4. os.replace(tmp, target) — atomic rename.

Consumers: FilesystemStore, ManifestManager.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

from venruk.reports._write import atomic_write_text
from venruk.store.exceptions import StoreWriteError


def compute_integrity_hash(payload: dict[str, Any]) -> str:
    """SHA-256 content hash for TF-2 integrity verification."""
    content = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(content.encode()).hexdigest()


class StoreWriter:
    """
    Serializes and atomically writes Intelligence Store artefacts to disk.

    All write operations accept a ``dict`` payload and a target ``Path``.
    The directory must already exist; use ``StoreWriter.ensure_dir()`` to
    create it when needed.

    Raises
    ------
    StoreWriteError
        Wraps any I/O error that occurs during the atomic write.
    """

    @staticmethod
    def ensure_dir(path: Path) -> None:
        """Create *path* and any missing parents. No-op if it already exists."""
        path.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def write_json(target: Path, payload: dict[str, Any], *, indent: int = 2) -> None:
        """
        Serialise *payload* as JSON and write it atomically to *target*.

        Parameters
        ----------
        target:
            Destination path.  The parent directory must exist.
        payload:
            A JSON-serialisable dictionary.
        indent:
            JSON indentation level (default 2 spaces for readability).

        Raises
        ------
        StoreWriteError
            If serialisation or the atomic write fails.
        """
        try:
            content = json.dumps(payload, indent=indent, ensure_ascii=False)
            atomic_write_text(target, content)
        except Exception as exc:
            raise StoreWriteError(
                f"Failed to write store artefact to '{target}': {exc}"
            ) from exc

    @staticmethod
    def write_json_with_integrity(
        target: Path,
        payload: dict[str, Any],
        *,
        indent: int = 2,
    ) -> str:
        """
        Write JSON atomically and return integrity_hash (TF-2).

        Adds ``integrity_hash`` to payload before write if not already set.
        """
        ih = compute_integrity_hash(payload)
        if "integrity_hash" not in payload:
            payload = {**payload, "integrity_hash": ih}
        StoreWriter.write_json(target, payload, indent=indent)
        return ih

    @staticmethod
    def write_text(target: Path, content: str) -> None:
        """
        Write a plain-text string atomically to *target*.

        Used for the ``latest`` pointer file which contains a bare scan_id.

        Raises
        ------
        StoreWriteError
        """
        try:
            atomic_write_text(target, content)
        except Exception as exc:
            raise StoreWriteError(
                f"Failed to write text to '{target}': {exc}"
            ) from exc

    @staticmethod
    def _write_json_to_file(fh, payload: dict[str, Any], *, indent: int = 2) -> None:
        """Write *payload* as JSON to an already-open (and locked) file handle."""
        content = json.dumps(payload, indent=indent, ensure_ascii=False)
        fh.write(content)
        fh.flush()
        os.fsync(fh.fileno())
