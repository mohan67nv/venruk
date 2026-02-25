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

import json
from pathlib import Path
from typing import Any

from venruk.reports._write import atomic_write_text
from venruk.store.exceptions import StoreWriteError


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
                f"Failed to write text file '{target}': {exc}"
            ) from exc
