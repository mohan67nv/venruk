"""
Atomic file write helper for report generators.

All report writers (json, sarif, markdown, html) share this implementation.

Algorithm
---------
1. Serialize content to a string (done by the caller).
2. Open ``<target>.tmp`` in the same directory.
3. Write the payload.
4. flush() — Python buffer → OS page cache.
5. fsync() — OS page cache → disk.
6. close() — release fd (context-manager).
7. os.replace(tmp, target) — atomic rename.

Platform notes
--------------
POSIX (Linux, macOS):  rename(2) is atomic on the same filesystem.
Windows:               os.replace() → MoveFileExW(MOVEFILE_REPLACE_EXISTING),
                       effectively atomic for same-volume operations on NTFS.

The ``.tmp`` file is always written to the same directory as the target,
guaranteeing same-filesystem (same-volume) semantics on all platforms.
"""
from __future__ import annotations

import os
from pathlib import Path


def atomic_write_text(target: Path, content: str, encoding: str = "utf-8") -> None:
    """
    Write *content* to *target* atomically.

    A temporary sibling file ``<target>.tmp`` is written, fsynced, then
    renamed over *target*.  If the write to the temp file fails, *target*
    is left intact.
    """
    tmp = target.with_suffix(target.suffix + ".tmp")
    with open(tmp, "w", encoding=encoding) as fh:
        fh.write(content)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, target)
